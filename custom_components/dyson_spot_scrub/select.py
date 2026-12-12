"""Select platform for Dyson Spot+Scrub.

Provides:
  • One global cleaning-mode select (applies when cleaning all rooms at once)
  • Four per-room selects, created dynamically when the robot reports its map:
      - Room <name> Cleaning Mode
      - Room <name> Cleaning Strategy
      - Room <name> Water Level
      - Room <name> Clean Repetitions  (unique ID suffix still mop_repetitions)

Per-room array-index mapping (confirmed from FutuRazor MQTT captures, Oct 2026):
  [3]  cleaningMode      0=Vacuum  1=Vacuum+Mop  2=Mop  3=Vacuum then Mop
  [4]  cleaningStrategy  0=Auto  1=Boost  2=Quiet  3=Quick
  [5]  waterLevel        99=Very Low  0=Low  1=Medium  2=High
  [6]  repetitions       0=One pass  1=Two passes (applies to vacuum-only too)
  [7]  R2 Nurovi only: vacuum passes. On the R2 the one Repetitions select
       reads and writes [6] and/or [7] by clean type, like the MyDyson app.
"""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    CONF_SERIAL,
    CLEANING_MODES,
    CLEANING_MODES_NO_MOP,
    DEFAULT_MODE,
    MODE_TO_INT,
)
from .coordinator import DysonCoordinator
from .entity_helpers import device_info, has_mop, is_nurovi_r2, room_slug, supports_map_selection
from .maps import map_id
from .station_entity import StationEntity
from .station_settings import R2_SELECT_OPTIONS, SELECTS
from .dyson_mqtt import _room_display_name, is_any_cleaning, room_repetitions, start_block_reason

_LOGGER = logging.getLogger(__name__)


# ── Per-room option maps ──────────────────────────────────────────────────────

_CLEANING_MODE_OPTIONS: dict[int, str] = {
    0: "Vacuum",
    1: "Vacuum and Mop",
    2: "Mop",
    3: "Vacuum then Mop",
}
_CLEANING_STRATEGY_OPTIONS: dict[int, str] = {
    0: "Auto",
    1: "Boost",
    2: "Quiet",
    3: "Quick",
}
# [5] uses a non-standard encoding — 99 means "Very Low" (not 3)
_WATER_LEVEL_OPTIONS: dict[int, str] = {
    99: "Very Low",
    0:  "Low",
    1:  "Medium",
    2:  "High",
}
# The R2 Nurovi app offers Low, Medium and High only (no Very Low).
_R2_WATER_LEVEL_OPTIONS = {k: v for k, v in _WATER_LEVEL_OPTIONS.items() if k != 99}
_MOP_REPETITIONS_OPTIONS: dict[int, str] = {
    0: "One Pass",
    1: "Two Passes",
}

# Inverse maps (display label → raw int)
_INV_CLEANING_MODE     = {v: k for k, v in _CLEANING_MODE_OPTIONS.items()}
_INV_CLEANING_STRATEGY = {v: k for k, v in _CLEANING_STRATEGY_OPTIONS.items()}
_INV_WATER_LEVEL       = {v: k for k, v in _WATER_LEVEL_OPTIONS.items()}
_INV_MOP_REPETITIONS   = {v: k for k, v in _MOP_REPETITIONS_OPTIONS.items()}
_INV_R2_WATER_LEVEL    = {v: k for k, v in _R2_WATER_LEVEL_OPTIONS.items()}
# A robot without a mop (Dyson R1 Nurovi Dry, #49) only vacuums.
_NO_MOP_CLEANING_MODE_OPTIONS = {0: "Vacuum"}
_INV_NO_MOP_CLEANING_MODE     = {"Vacuum": 0}

# Descriptor tuples: (select_type, label, icon, array_index, options_map, inverse_map)
_ROOM_SELECT_DESCRIPTORS = [
    (
        "cleaning_mode", "Cleaning Mode", "mdi:robot-vacuum",
        3, _CLEANING_MODE_OPTIONS, _INV_CLEANING_MODE,
    ),
    (
        "cleaning_strategy", "Cleaning Strategy", "mdi:tune",
        4, _CLEANING_STRATEGY_OPTIONS, _INV_CLEANING_STRATEGY,
    ),
    (
        "water_level", "Water Level", "mdi:water",
        5, _WATER_LEVEL_OPTIONS, _INV_WATER_LEVEL,
    ),
    (
        # Shown as "Clean Repetitions", matching the planner card: two passes
        # also apply to vacuum-only cleans (#35). The select_type stays
        # "mop_repetitions" so unique IDs, entity IDs and the card's lookup
        # (by unique ID) are unchanged.
        "mop_repetitions", "Clean Repetitions", "mdi:repeat",
        6, _MOP_REPETITIONS_OPTIONS, _INV_MOP_REPETITIONS,
    ),
]


# ── Setup entry ───────────────────────────────────────────────────────────────

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DysonCoordinator = hass.data[DOMAIN][entry.entry_id]
    r2 = is_nurovi_r2(entry)
    mop = has_mop(entry)
    # Both station selects are mop settings, so a robot without a mop has none (#49).
    if mop:
        async_add_entities([DysonStationSelect(coordinator, entry, key, name,
                                               R2_SELECT_OPTIONS.get(key, options) if r2 else options)
                            for key, (name, options) in SELECTS.items()])
    known_rooms: set[str] = set()

    # Global cleaning-mode select — created immediately, no room data needed
    async_add_entities([DysonCleaningModeSelectEntity(coordinator, entry)])
    # Map selection: confirmed on the Spot+Scrub AI (RB05) and the R1 Nurovi (RB07, #79).
    if supports_map_selection(entry):
        async_add_entities([DysonMapSelectEntity(coordinator, entry)])

    @callback
    def _check_for_new_rooms() -> None:
        """Create per-room select entities for any rooms not yet registered."""
        new_rooms = [r for r in coordinator.room_names if r not in known_rooms]
        if not new_rooms:
            return
        known_rooms.update(new_rooms)
        _LOGGER.info(
            "[%s] Creating per-room select entities for: %s",
            coordinator.serial, new_rooms,
        )
        entities: list[SelectEntity] = []
        for room_name in new_rooms:
            for select_type, label, icon, array_index, options_map, inverse_map in _ROOM_SELECT_DESCRIPTORS:
                if not mop and select_type == "water_level":
                    continue
                if not mop and select_type == "cleaning_mode":
                    options_map, inverse_map = (_NO_MOP_CLEANING_MODE_OPTIONS,
                                                _INV_NO_MOP_CLEANING_MODE)
                if r2 and select_type == "water_level":
                    options_map, inverse_map = _R2_WATER_LEVEL_OPTIONS, _INV_R2_WATER_LEVEL
                entities.append(
                    DysonRoomSelectEntity(
                        coordinator=coordinator,
                        entry=entry,
                        room_name=room_name,
                        select_type=select_type,
                        label=label,
                        icon=icon,
                        array_index=array_index,
                        options_map=options_map,
                        inverse_map=inverse_map,
                    )
                )
        async_add_entities(entities)

    class _RoomWatcher:
        """Thin listener shim — receives coordinator notifications and checks for new rooms."""
        def async_write_ha_state(self) -> None:
            _check_for_new_rooms()

    coordinator.async_add_listener(_RoomWatcher())
    _check_for_new_rooms()


# ── Global cleaning-mode select ───────────────────────────────────────────────

class DysonMapSelectEntity(SelectEntity):
    """Select an existing map, with state confirmed by robot telemetry."""

    _attr_has_entity_name = True
    _attr_translation_key = "active_map"
    _attr_icon = "mdi:map-marker-path"
    _attr_should_poll = False

    def __init__(self, coordinator: DysonCoordinator, entry: ConfigEntry) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.data[CONF_SERIAL]}_active_map"
        self._attr_device_info = device_info(entry)

    async def async_added_to_hass(self) -> None:
        self._coordinator.async_add_listener(self)
        await self._coordinator.async_setup_maps()

    async def async_will_remove_from_hass(self) -> None:
        self._coordinator.async_remove_listener(self)

    @property
    def available(self) -> bool:
        mqtt = self._coordinator.mqtt
        return bool(mqtt and mqtt.available and getattr(mqtt, "maps_known", False) and self.options)

    @property
    def options(self) -> list[str]:
        return [item["option"] for item in getattr(self._coordinator.mqtt, "maps", [])]

    @property
    def current_option(self) -> str | None:
        identity = map_id(self._coordinator.state.get("persistentMapId"))
        return next((item["option"] for item in getattr(self._coordinator.mqtt, "maps", [])
                     if item["map_id"] == identity), None)

    @property
    def extra_state_attributes(self) -> dict:
        mqtt = self._coordinator.mqtt
        switching = bool(getattr(mqtt, "map_switching", False))
        return {
            "maps": [dict(item) for item in getattr(mqtt, "maps", [])],
            "map_id": map_id(self._coordinator.state.get("persistentMapId")),
            "can_change": bool(self.available and not switching
                               and not getattr(self._coordinator, "sequence_running", False)
                               and start_block_reason(self._coordinator.state, True) is None),
            "switching": switching,
        }

    async def async_select_option(self, option: str) -> None:
        if not self.extra_state_attributes["can_change"]:
            raise HomeAssistantError("Map switching is unavailable in the current robot state")
        item = next((item for item in self._coordinator.mqtt.maps if item["option"] == option), None)
        if item is None:
            raise HomeAssistantError("This saved map is no longer available")
        await self._coordinator.async_select_map(item["map_id"])


class DysonCleaningModeSelectEntity(SelectEntity):
    """Drop-down for selecting the cleaning mode applied when starting all rooms."""

    _attr_has_entity_name = True
    _attr_translation_key = "vacuum_mode"
    _attr_icon = "mdi:robot-vacuum"
    _attr_should_poll = False
    _attr_options = CLEANING_MODES

    def __init__(self, coordinator: DysonCoordinator, entry: ConfigEntry) -> None:
        self._coordinator = coordinator
        if not has_mop(entry):
            self._attr_options = CLEANING_MODES_NO_MOP
        self._attr_unique_id = f"{entry.data[CONF_SERIAL]}_cleaning_mode"
        self._attr_device_info = device_info(entry)
        self._attr_current_option = coordinator.current_mode or DEFAULT_MODE

    async def async_added_to_hass(self) -> None:
        self._coordinator.async_add_listener(self)

    async def async_will_remove_from_hass(self) -> None:
        self._coordinator.async_remove_listener(self)

    @property
    def available(self) -> bool:
        return self._coordinator.mqtt is not None and self._coordinator.mqtt.available

    @property
    def current_option(self) -> str:
        return self._coordinator.current_mode or DEFAULT_MODE

    async def async_select_option(self, option: str) -> None:
        """Update the coordinator's mode; if cleaning now, switch the robot immediately."""
        if option not in self._attr_options:
            _LOGGER.warning("Unknown cleaning mode: %s", option)
            return

        self._coordinator.current_mode = option
        self._coordinator._async_notify_listeners()

        # Mirrors DysonVacuumEntity.async_set_fan_speed. start_mode() refuses
        # to start while a job is active, so this branch is currently a no-op
        # (logs "start blocked"); the new mode applies to the next clean.
        # Left as-is pending hardware investigation of mid-clean mode changes.
        if self._coordinator.mqtt and is_any_cleaning(self._coordinator.state):
            mode_int = MODE_TO_INT.get(option)
            await self.hass.async_add_executor_job(
                self._coordinator.mqtt.start_mode, mode_int
            )

    @callback
    def async_write_ha_state(self) -> None:
        super().async_write_ha_state()


# ── Per-room select entity ────────────────────────────────────────────────────

class DysonRoomSelectEntity(SelectEntity):
    """Select entity for a single room preference (mode, strategy, water, passes).

    Reads the current value directly from the robot's cached preference array
    and publishes the full updated array back via service.set_preference whenever
    the user changes the option — without starting a clean cycle.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        *,
        coordinator: DysonCoordinator,
        entry: ConfigEntry,
        room_name: str,
        select_type: str,
        label: str,
        icon: str,
        array_index: int,
        options_map: dict[int, str],
        inverse_map: dict[str, int],
    ) -> None:
        self._coordinator  = coordinator
        self._room_name    = room_name
        self._select_type  = select_type
        self._array_index  = array_index
        self._options_map  = options_map
        self._inverse_map  = inverse_map

        self._attr_unique_id = (
            f"{entry.data[CONF_SERIAL]}_room_{room_slug(room_name)}_{select_type}"
        )
        # Translated name, e.g. "Room Kitchen Cleaning Mode" (#57).
        self._attr_translation_key = f"room_{select_type}"
        label = getattr(coordinator, "room_label", None)
        self._attr_translation_placeholders = {
            "room": label(room_name) if callable(label) else room_name}
        self._attr_icon      = icon
        self._attr_options   = list(options_map.values())
        self._attr_device_info = device_info(entry)

    # ── HA lifecycle ──────────────────────────────────────────────────────────

    async def async_added_to_hass(self) -> None:
        self._coordinator.async_add_listener(self)

    async def async_will_remove_from_hass(self) -> None:
        self._coordinator.async_remove_listener(self)

    # ── Entity state ──────────────────────────────────────────────────────────

    def _find_room_prefs(self) -> list | None:
        """Return the preference array for this room, or None if not yet cached."""
        if not self._coordinator.mqtt:
            return None
        for room in self._coordinator.mqtt.room_preferences:
            if _room_display_name(room[1]).casefold() == self._room_name.casefold():
                return room
        return None

    @property
    def available(self) -> bool:
        return (
            self._coordinator.mqtt is not None
            and self._coordinator.mqtt.available
            and self._find_room_prefs() is not None
        )

    @property
    def current_option(self) -> str | None:
        room = self._find_room_prefs()
        if room is None or len(room) <= self._array_index:
            return None
        if self._select_type == "mop_repetitions":
            mqtt = self._coordinator.mqtt
            split = bool(mqtt and getattr(mqtt, "splits_repetitions", False))
            return self._options_map.get(room_repetitions(room, split))
        return self._options_map.get(room[self._array_index])

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Expose the stable map room ID so cards survive display-name changes."""
        room = self._find_room_prefs()
        if room is None or not room:
            return None
        return {"room_id": str(room[0])}

    # ── User interaction ──────────────────────────────────────────────────────

    async def async_select_option(self, option: str) -> None:
        raw = self._inverse_map.get(option)
        if raw is None:
            _LOGGER.warning(
                "[%s] Unknown %s option: %r",
                self._coordinator.serial, self._select_type, option,
            )
            return

        room = self._find_room_prefs()
        if room is None:
            _LOGGER.warning(
                "[%s] Cannot set %s: room %r not in preference cache",
                self._coordinator.serial, self._select_type, self._room_name,
            )
            return

        mqtt = self._coordinator.mqtt
        if mqtt is None:
            raise HomeAssistantError("The Dyson vacuum is unavailable")

        # Send only this field's change. edit_room_setting() reads the latest
        # base (including any not-yet-confirmed edit), applies the change and
        # publishes as one serialised step, so overlapping edits don't undo
        # each other. The cache this entity displays is only updated by the
        # robot's own preference reply, so until it arrives the dropdown keeps
        # showing the old value, and a failed send needs no rollback.
        try:
            saved = await self.hass.async_add_executor_job(
                mqtt.edit_room_setting, room[0], self._array_index, raw)
        except Exception as exc:  # noqa: BLE001 — surface any send failure to the user
            _LOGGER.warning("[%s] Saving %s for %s raised: %s",
                            self._coordinator.serial, self._select_type, self._room_name, exc)
            saved = False
        if not saved:
            self.async_write_ha_state()
            raise HomeAssistantError(f"Could not save {self._select_type} for {self._room_name}")

        # Accepted by the MQTT client only. The robot's preference reply will
        # update current_option via the coordinator when it arrives.
        self.async_write_ha_state()

    @callback
    def async_write_ha_state(self) -> None:
        super().async_write_ha_state()


class DysonStationSelect(StationEntity, SelectEntity):
    """Select among station settings observed in the MyDyson app."""

    _attr_icon = "mdi:tune"

    def __init__(self, coordinator, entry, key, name, options):
        super().__init__(coordinator, entry, key, name)
        self._base_options = list(options)

    @property
    def options(self):
        # A value the robot reports is always listed, so it never shows as
        # invalid; only listed values can be chosen.
        current = self.setting_value
        if current and current not in self._base_options:
            return [*self._base_options, current]
        return list(self._base_options)

    @property
    def current_option(self):
        return self.setting_value

    async def async_select_option(self, option):
        if option not in self.options:
            raise HomeAssistantError("Unsupported station setting")
        await self._async_set_setting(option)
