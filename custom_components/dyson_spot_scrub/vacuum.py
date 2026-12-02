"""Vacuum entity for the Dyson Spot+Scrub AI."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumEntityFeature,
    VacuumActivity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    CONF_SERIAL,
    CLEANING_MODES,
    CLEANING_MODES_NO_MOP,
    MODE_TO_INT,
    DEFAULT_MODE,
    FAULT_CODE_MESSAGES,
)
from .zone_cleaning import (validate_zone_strategy, rectangle_points, validate_map_id,
                            validate_zone_mode, validate_zone_water, validate_zone_passes)
from .coordinator import DysonCoordinator
from .entity_helpers import device_info, has_mop
from .dyson_mqtt import (
    is_any_cleaning,
    is_docked,
    is_charging,
    is_paused,
    has_fault,
    active_fault_code,
    dock_needs_maintenance,
    RUNNING_STATES,
    start_block_reason,
)

SERVICE_CLEAN_ROOM   = "clean_room"
SERVICE_CLEAN_ROOMS  = "clean_rooms"
SERVICE_CANCEL_DRYING = "cancel_drying"
SERVICE_SAVE_ROOM_SETTINGS = "save_room_settings"
SERVICE_START_ROOMS_WITH_SETTINGS = "start_rooms_with_settings"
ATTR_ROOM            = "room"
ATTR_ROOMS           = "rooms"
ATTR_ENTITY_ID       = "entity_id"
ATTR_ROOM_IDS        = "room_ids"
ATTR_ROOM_SETTINGS   = "room_settings"

_CARD_ENTITY_SCHEMA = vol.All(cv.ensure_list, [cv.entity_id])
# entity_id is optional on these two for existing automations: with one robot
# configured it may be omitted; with several it is required.
_CLEAN_ROOM_SCHEMA  = vol.Schema({
    vol.Optional(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
    vol.Required(ATTR_ROOM): cv.string,
})
_CLEAN_ROOMS_SCHEMA = vol.Schema({
    vol.Optional(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
    vol.Required(ATTR_ROOMS): vol.All(cv.ensure_list, [cv.string]),
})
_SAVE_ROOM_SETTINGS_SCHEMA = vol.Schema({
    vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
    vol.Required(ATTR_ROOM_SETTINGS): dict,
})
_START_ROOMS_WITH_SETTINGS_SCHEMA = vol.Schema({
    vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
    vol.Required(ATTR_ROOM_IDS): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional(ATTR_ROOM_SETTINGS, default={}): dict,
})

_LOGGER = logging.getLogger(__name__)


def _require_start_ready(coordinator: DysonCoordinator) -> None:
    """Reject new jobs before changing preferences or scheduling room work."""
    mqtt = coordinator.mqtt
    if getattr(mqtt, "map_switching", False):
        raise HomeAssistantError("Cannot start a new clean: map switching")
    reason = start_block_reason(mqtt.state if mqtt else {}, bool(mqtt and mqtt.available))
    if reason:
        raise HomeAssistantError(f"Cannot start a new clean: {reason.replace('_', ' ')}")

SUPPORTED_FEATURES = (
    VacuumEntityFeature.START
    | VacuumEntityFeature.STOP
    | VacuumEntityFeature.PAUSE
    | VacuumEntityFeature.RETURN_HOME
    | VacuumEntityFeature.FAN_SPEED
    | VacuumEntityFeature.STATE
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DysonCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DysonVacuumEntity(coordinator, entry)])

    # Domain services are registered once, by the first entry to load, and
    # resolve their target robot at call time. Every service acts on exactly
    # one robot. clean_room / clean_rooms used to act on EVERY connected robot;
    # they now take an optional entity_id, required when several are set up.
    if not hass.services.has_service(DOMAIN, SERVICE_CLEAN_ROOM):

        async def _handle_clean_room(call: ServiceCall) -> None:
            coordinator = _get_room_service_coordinator(call)
            _require_start_ready(coordinator)
            room = call.data[ATTR_ROOM]
            started = await hass.async_add_executor_job(
                coordinator.mqtt.start_room, room, MODE_TO_INT.get(coordinator.current_mode))
            if not started:
                raise HomeAssistantError(f"Could not start cleaning {room!r}")

        hass.services.async_register(
            DOMAIN,
            SERVICE_CLEAN_ROOM,
            _handle_clean_room,
            schema=_CLEAN_ROOM_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CLEAN_ROOMS):

        async def _handle_clean_rooms(call: ServiceCall) -> None:
            coordinator = _get_room_service_coordinator(call)
            _require_start_ready(coordinator)
            # One sequence at a time; the coordinator claims the task slot (#42).
            refused = coordinator.async_start_sequential(call.data[ATTR_ROOMS])
            if refused:
                raise HomeAssistantError(f"Cannot start a new clean: {refused.replace('_', ' ')}")

        hass.services.async_register(
            DOMAIN,
            SERVICE_CLEAN_ROOMS,
            _handle_clean_rooms,
            schema=_CLEAN_ROOMS_SCHEMA,
        )

    def _get_room_service_coordinator(call: ServiceCall) -> DysonCoordinator:
        """The robot for clean_room / clean_rooms: the named one, or the only one."""
        if call.data.get(ATTR_ENTITY_ID):
            return _get_target_coordinator(call)
        robots = [c for c in hass.data.get(DOMAIN, {}).values()
                  if isinstance(c, DysonCoordinator)]
        if len(robots) != 1:
            raise HomeAssistantError(
                "Several Dyson robots are set up: choose one with entity_id"
                if robots else "No Dyson robot is set up")
        coordinator = robots[0]
        if not coordinator.mqtt or not coordinator.mqtt.available:
            raise HomeAssistantError("The Dyson vacuum is disconnected")
        return coordinator

    def _get_target_coordinator(call: ServiceCall) -> DysonCoordinator:
        """Resolve a card action to exactly one configured vacuum."""
        entity_ids = call.data[ATTR_ENTITY_ID]
        if len(entity_ids) != 1:
            raise HomeAssistantError("Select exactly one Dyson vacuum entity")
        registry_entry = er.async_get(hass).async_get(entity_ids[0])
        if (
            registry_entry is None
            or registry_entry.platform != DOMAIN
            or not registry_entry.config_entry_id
            or not registry_entry.entity_id.startswith("vacuum.")
        ):
            raise HomeAssistantError("The selected entity is not a Dyson vacuum")
        coordinator = hass.data.get(DOMAIN, {}).get(registry_entry.config_entry_id)
        if not isinstance(coordinator, DysonCoordinator) or not coordinator.mqtt:
            raise HomeAssistantError("The selected Dyson vacuum is unavailable")
        if not coordinator.mqtt.available:
            raise HomeAssistantError("The selected Dyson vacuum is disconnected")
        return coordinator

    if not hass.services.has_service(DOMAIN, "clean_whole_home"):

        async def _handle_clean_whole_home(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            await coordinator.async_clean_whole_home()

        hass.services.async_register(
            DOMAIN, "clean_whole_home", _handle_clean_whole_home,
            schema=vol.Schema({vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA}),
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CANCEL_DRYING):

        async def _handle_cancel_drying(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            if coordinator.state.get("dockState") != "DRYING_MOP":
                raise HomeAssistantError("The selected Dyson vacuum is not drying its mop roller")
            sent = await hass.async_add_executor_job(coordinator.mqtt.cancel_drying)
            if not sent:
                raise HomeAssistantError("Could not send the drying cancellation command")
            # Do not fake IDLE or zero remaining time: wait for robot telemetry.

        hass.services.async_register(
            DOMAIN,
            SERVICE_CANCEL_DRYING,
            _handle_cancel_drying,
            schema=vol.Schema({vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA}),
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SAVE_ROOM_SETTINGS):

        async def _handle_save_room_settings(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            saved = await hass.async_add_executor_job(
                coordinator.mqtt.save_room_settings,
                call.data[ATTR_ROOM_SETTINGS],
            )
            if not saved:
                raise HomeAssistantError("Could not save the room settings")
            coordinator._async_update_rooms_and_notify()

        hass.services.async_register(
            DOMAIN,
            SERVICE_SAVE_ROOM_SETTINGS,
            _handle_save_room_settings,
            schema=_SAVE_ROOM_SETTINGS_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_START_ROOMS_WITH_SETTINGS):

        async def _handle_start_rooms_with_settings(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            _require_start_ready(coordinator)
            started = await hass.async_add_executor_job(
                coordinator.mqtt.start_rooms_with_settings,
                call.data[ATTR_ROOM_IDS],
                call.data[ATTR_ROOM_SETTINGS],
            )
            if not started:
                raise HomeAssistantError("Could not start cleaning with the supplied room settings")
            coordinator._async_update_rooms_and_notify()

        hass.services.async_register(
            DOMAIN,
            SERVICE_START_ROOMS_WITH_SETTINGS,
            _handle_start_rooms_with_settings,
            schema=_START_ROOMS_WITH_SETTINGS_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, "clean_zone"):

        async def _handle_clean_zone(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            if not coordinator.mqtt.supports_zone_clean:
                raise HomeAssistantError(
                    "Zone cleaning isn't confirmed on this robot model yet")
            # One clean at a time: never start a zone between a sequence's rooms (#42).
            if coordinator.sequence_running:
                raise HomeAssistantError("Cannot start a new clean: sequence running")
            _require_start_ready(coordinator)
            try:
                map_id = validate_map_id(call.data["map_id"])
                rectangle_points(call.data["rectangle"])
                strategy = validate_zone_strategy(call.data.get("cleaning_strategy", "auto"))
                mode = validate_zone_mode(call.data.get("clean_type", "vacuum"))
                water = validate_zone_water(call.data.get("water_level", "low"))
                mop_passes = validate_zone_passes(call.data.get("mop_passes", 1))
                dry_passes = validate_zone_passes(call.data.get("dry_passes", 1))
            except (ValueError, OverflowError) as exc:
                raise HomeAssistantError(str(exc)) from exc
            if str(coordinator.mqtt.state.get("persistentMapId")) != map_id:
                raise HomeAssistantError("The selected map is no longer the robot's active map")
            started = await hass.async_add_executor_job(
                coordinator.mqtt.start_zone, map_id, call.data["rectangle"], strategy,
                mode, water, mop_passes, dry_passes)
            if not started:
                raise HomeAssistantError("Could not send the zone start; check robot readiness and map")

        hass.services.async_register(
            DOMAIN, "clean_zone", _handle_clean_zone,
            schema=vol.Schema({
                vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
                vol.Required("map_id"): vol.Any(str, int),
                vol.Required("rectangle"): list,
                vol.Optional("cleaning_strategy"): validate_zone_strategy,
                vol.Optional("clean_type"): validate_zone_mode,
                vol.Optional("water_level"): validate_zone_water,
                vol.Optional("mop_passes"): validate_zone_passes,
                vol.Optional("dry_passes"): validate_zone_passes,
            }),
        )


    if not hass.services.has_service(DOMAIN, "skip_current_room"):

        async def _handle_skip_current_room(call: ServiceCall) -> None:
            coordinator = _get_target_coordinator(call)
            sent = await hass.async_add_executor_job(coordinator.mqtt.skip_current_room)
            if not sent:
                raise HomeAssistantError(
                    "Skip room only works while the robot is cleaning rooms")

        hass.services.async_register(
            DOMAIN, "skip_current_room", _handle_skip_current_room,
            schema=vol.Schema({vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA}),
        )

    # ── Schedules (#67) ───────────────────────────────────────────────────────
    _register_schedule_services(hass, _get_target_coordinator)


def _register_schedule_services(hass: HomeAssistant, get_target) -> None:
    """set_schedule (create or change) and delete_schedule, for one robot."""
    from homeassistant import core as ha_core
    from .schedules import ScheduleError

    schedule_id = vol.Any(int, cv.string)
    set_schema = vol.Schema({
        vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
        vol.Optional("schedule_id"): schedule_id,
        vol.Optional("days"): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional("time"): cv.string,
        vol.Optional("enabled"): bool,
        vol.Optional(ATTR_ROOM_IDS): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_ROOM_SETTINGS): dict,
    })
    delete_schema = vol.Schema({
        vol.Required(ATTR_ENTITY_ID): _CARD_ENTITY_SCHEMA,
        vol.Required("schedule_id"): schedule_id,
    })

    def _id(call: ServiceCall) -> int | None:
        value = call.data.get("schedule_id")
        if value is None:
            return None
        try:
            return int(str(value).strip())
        except ValueError as exc:
            raise HomeAssistantError(f"Not a schedule ID: {value!r}") from exc

    response = getattr(getattr(ha_core, "SupportsResponse", None), "OPTIONAL", None)

    if not hass.services.has_service(DOMAIN, "set_schedule"):

        async def _handle_set_schedule(call: ServiceCall):
            coordinator = get_target(call)
            try:
                schedule = await coordinator.async_set_schedule(
                    schedule_id=_id(call),
                    days=call.data.get("days"),
                    start_time=call.data.get("time"),
                    enabled=call.data.get("enabled"),
                    room_ids=call.data.get(ATTR_ROOM_IDS),
                    room_settings=call.data.get(ATTR_ROOM_SETTINGS),
                )
            except ScheduleError as exc:
                raise HomeAssistantError(str(exc)) from exc
            return {"schedule": schedule}

        extra = {"supports_response": response} if response is not None else {}
        hass.services.async_register(DOMAIN, "set_schedule", _handle_set_schedule,
                                     schema=set_schema, **extra)

    if not hass.services.has_service(DOMAIN, "delete_schedule"):

        async def _handle_delete_schedule(call: ServiceCall) -> None:
            coordinator = get_target(call)
            try:
                await coordinator.async_delete_schedule(_id(call))
            except ScheduleError as exc:
                raise HomeAssistantError(str(exc)) from exc

        hass.services.async_register(DOMAIN, "delete_schedule", _handle_delete_schedule,
                                     schema=delete_schema)


class DysonVacuumEntity(StateVacuumEntity):
    """Represents the Dyson Spot+Scrub AI robot vacuum."""

    _attr_has_entity_name       = True
    _attr_name                  = None          # uses device name as entity name
    _attr_supported_features    = SUPPORTED_FEATURES
    _attr_fan_speed_list        = CLEANING_MODES
    _attr_should_poll           = False

    def __init__(self, coordinator: DysonCoordinator, entry: ConfigEntry) -> None:
        self._coordinator   = coordinator
        self._entry         = entry
        self._serial        = entry.data[CONF_SERIAL]
        self._attr_unique_id = f"{self._serial}_vacuum"
        if not has_mop(entry):      # Dyson R1 Nurovi Dry: vacuum only (#49)
            self._attr_fan_speed_list = CLEANING_MODES_NO_MOP

        self._attr_device_info = device_info(entry)

    # ── HA lifecycle ──────────────────────────────────────────────────────────

    async def async_added_to_hass(self) -> None:
        self._coordinator.async_add_listener(self)

    async def async_will_remove_from_hass(self) -> None:
        self._coordinator.async_remove_listener(self)

    # ── State properties ──────────────────────────────────────────────────────

    @property
    def available(self) -> bool:
        """True only while connected and the robot is reachable."""
        return self._coordinator.mqtt is not None and self._coordinator.mqtt.available

    @property
    def activity(self) -> VacuumActivity | None:
        state = self._mqtt_state
        if has_fault(state):
            return VacuumActivity.ERROR
        robot_state = state.get("state", "")
        if robot_state == "FULL_CLEAN_PAUSED":
            return VacuumActivity.PAUSED
        if robot_state in RUNNING_STATES:
            return VacuumActivity.CLEANING
        # FULL_CLEAN_ABORTED: driving back after Home (R2 capture, Nov 2026).
        # ABORTED: the R1 retrying the dock after a clean ended (#31, Nov 2026).
        if robot_state in {"RETURNING_TO_BASE", "MAPPING", "FULL_CLEAN_ABORTED", "ABORTED"}:
            return VacuumActivity.RETURNING
        if is_charging(state):
            return VacuumActivity.DOCKED
        if is_docked(state):
            return VacuumActivity.DOCKED
        return VacuumActivity.IDLE

    @property
    def fan_speed(self) -> str:
        return self._coordinator.current_mode or DEFAULT_MODE

    @property
    def _mqtt_state(self) -> dict:
        return self._coordinator.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose room names and fault diagnostics for automations."""
        reason = ("map_switching" if getattr(self._coordinator.mqtt, "map_switching", False)
                  else start_block_reason(self._mqtt_state, self.available))
        attrs: dict[str, Any] = {
            "ready_to_start": reason is None,
            "map_id": self._mqtt_state.get("persistentMapId"),
            "start_block_reason": reason,
        }
        if self._coordinator.mqtt:
            state = self._coordinator.state

            # Where the robot is now (#53); None when docked or unknown.
            attrs["current_room"] = getattr(self._coordinator, "current_room", None)

            # Room list
            rooms = self._coordinator.mqtt.room_names
            if rooms or getattr(self._coordinator.mqtt, "maps_enabled", False):
                attrs["rooms"] = rooms

            # Actionable fault — human-readable string + raw code
            code = active_fault_code(state)
            if code is not None:
                attrs["fault_code"] = code
                message = getattr(self._coordinator, "fault_message", None)
                attrs["fault"] = (message(code) if callable(message)
                                  else FAULT_CODE_MESSAGES.get(code, f"Fault {code}"))

            # The last real fault, kept for ten minutes after the robot stops
            # reporting it, e.g. 597 replaced by a log-only code (#74).
            last_fault = getattr(self._coordinator, "last_fault", None)
            if callable(last_fault):
                kept = last_fault()
                if isinstance(kept, dict):
                    attrs["last_fault"] = kept

            # Dock maintenance flag (code 2103 — informational, not ERROR)
            if dock_needs_maintenance(state):
                attrs["dock_maintenance"] = True

            # Dock cycle state (IDLE / WASHING_MOP / DRYING_MOP / COLLECTING_DUST)
            dock_state = state.get("dockState")
            if dock_state:
                attrs["dock_state"] = dock_state
            if dock_state == "DRYING_MOP" and self.available:
                for key in ("drying_total_seconds", "drying_remaining_seconds", "drying_updated_at"):
                    if key in state:
                        attrs[key] = state[key]

            # Active cleaning type (VACUUMING / MOPPING / VACUUMING_AND_MOPPING)
            full_clean_action = state.get("fullCleanAction")
            if full_clean_action and full_clean_action != "NONE":
                attrs["full_clean_action"] = full_clean_action

        return attrs

    # ── Commands ──────────────────────────────────────────────────────────────

    async def async_start(self) -> None:
        """Resume the paused job or start a new clean.

        When paused, only resume() is sent: a general START would start a new
        job from scratch instead of continuing the paused one.
        """
        if is_paused(self._mqtt_state):
            await self.hass.async_add_executor_job(
                self._coordinator.mqtt.resume
            )
        else:
            _require_start_ready(self._coordinator)
            mode_int = MODE_TO_INT.get(self._coordinator.current_mode)
            await self.hass.async_add_executor_job(
                self._coordinator.mqtt.start_mode, mode_int
            )

    async def async_pause(self) -> None:
        """Pause an active clean."""
        await self.hass.async_add_executor_job(self._coordinator.mqtt.pause)

    async def async_stop(self, **kwargs: Any) -> None:
        """Stop cleaning; also cancels any in-flight sequential room task (P1 #2)."""
        await self._coordinator.async_stop()

    async def async_return_to_base(self, **kwargs: Any) -> None:
        """Return to base; also cancels any in-flight sequential room task (P1 #2)."""
        await self._coordinator.async_return_to_base()

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        """Select a cleaning mode. If already cleaning, starts the new mode immediately."""
        if fan_speed not in self._attr_fan_speed_list:
            _LOGGER.warning("Unknown fan speed/mode: %s", fan_speed)
            return
        if is_any_cleaning(self._mqtt_state):
            # The existing mode-switch path starts a new job, not a resume.
            _require_start_ready(self._coordinator)
        self._coordinator.current_mode = fan_speed
        self._coordinator._async_notify_listeners()

        # If the robot is currently cleaning, switch to the new mode immediately.
        # NOTE: start_block_reason() reports "cleaning_job_active" for every
        # running state, so _require_start_ready above rejects this path today.
        # Behaviour is intentionally unchanged: whether the robot supports a
        # mid-clean mode change (and with which command) needs investigating
        # on hardware before this guard is relaxed or replaced.
        if is_any_cleaning(self._mqtt_state):
            mode_int = MODE_TO_INT.get(fan_speed)
            await self.hass.async_add_executor_job(
                self._coordinator.mqtt.start_mode, mode_int
            )

    @callback
    def async_write_ha_state(self) -> None:
        """Called by coordinator on every MQTT state change."""
        super().async_write_ha_state()
