"""Dyson Spot+Scrub AI — Home Assistant integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir

from .const import (
    DOMAIN,
    PLATFORMS,
    CONF_AUTH_TOKEN,
    CONF_EXPERIMENTAL,
    CONF_PRODUCT_TYPE,
    CONF_SERIAL,
    CONF_MQTT_PREFIX,
    ISSUES_URL,
)
from .coordinator import DysonCoordinator
from .entity_helpers import has_mop, is_mop_only_entity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Dyson Spot+Scrub AI from a config entry."""
    token       = entry.data[CONF_AUTH_TOKEN]
    serial      = entry.data[CONF_SERIAL]
    mqtt_prefix = entry.data.get(CONF_MQTT_PREFIX, "NROB")
    verbose     = entry.options.get("log_mqtt", False)

    coordinator = DysonCoordinator(
        hass=hass,
        token=token,
        serial=serial,
        mqtt_prefix=mqtt_prefix,
        config_entry=entry,
        verbose=verbose,
    )

    # Schedules first (#67), so traffic seen right after connecting lands in
    # the saved copy.
    await coordinator.async_setup_schedules()

    # async_setup is non-fatal — it logs and retries in the background if the
    # initial MQTT connection fails.  Entities are always created; they show
    # as unavailable until MQTT connects.
    await coordinator.async_setup()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    # ── Remove orphaned entities from older versions ───────────────────────────
    # The "Clean Room" select entity (unique_id: <serial>_room_select) was
    # removed in v1.2.0 — clean it from the registry so it doesn't show as
    # "unavailable" on users upgrading from an earlier release.
    _purge_orphan_entities(hass, entry, serial)

    _report_experimental(hass, entry, mqtt_prefix)

    await _async_load_room_types(hass, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def _report_experimental(hass: HomeAssistant, entry: ConfigEntry, mqtt_prefix: str) -> None:
    """Ask owners of not-yet-supported robots to share a debug log."""
    issue_id = f"experimental_robot_{entry.entry_id}"
    if not entry.data.get(CONF_EXPERIMENTAL):
        ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    product_type = str(entry.data.get(CONF_PRODUCT_TYPE, "?"))
    _LOGGER.warning(
        "Experimental robot (product type %s, prefix %s): this Dyson model isn't "
        "supported yet. Please enable debug logging, run one clean, and share the "
        "log at %s (remove the serial number first)",
        product_type, mqtt_prefix, ISSUES_URL)
    ir.async_create_issue(
        hass, DOMAIN, issue_id,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        learn_more_url=f"{ISSUES_URL}/new",
        translation_key="experimental_robot",
        translation_placeholders={
            "name": entry.title,
            "product_type": product_type,
            "prefix": mqtt_prefix,
            "issues_url": ISSUES_URL,
        },
    )


def _purge_orphan_entities(hass: HomeAssistant, entry: ConfigEntry, serial: str) -> None:
    """Remove entity registry entries left behind by older versions."""
    obsolete_unique_ids = [
        ("select", f"{serial}_room_select"),   # removed in v1.2.0
    ]
    reg = er.async_get(hass)
    for platform, uid in obsolete_unique_ids:
        entity_id = reg.async_get_entity_id(platform, DOMAIN, uid)
        if entity_id:
            _LOGGER.info("Removing obsolete entity %s", entity_id)
            reg.async_remove(entity_id)
    if not has_mop(entry):
        _purge_mop_entities(reg, entry, serial)


def _purge_mop_entities(reg, entry: ConfigEntry, serial: str) -> None:
    """Remove mop-only entities once the robot has said it has no mop."""
    for ent in list(er.async_entries_for_config_entry(reg, entry.entry_id)):
        if is_mop_only_entity(ent.unique_id, serial):
            _LOGGER.info("Removing %s: this robot has no mop", ent.entity_id)
            reg.async_remove(ent.entity_id)


async def _async_load_room_types(hass: HomeAssistant, coordinator) -> None:
    """Standard room types in the user's language, for room entity names (#57)."""
    from homeassistant.helpers.translation import async_get_translations

    prefix = f"component.{DOMAIN}.selector.room_type.options."
    days = f"component.{DOMAIN}.selector.weekday.options."
    faults = f"component.{DOMAIN}.selector.fault.options."
    try:
        translations = await async_get_translations(
            hass, hass.config.language, "selector", {DOMAIN})
    except Exception as exc:  # noqa: BLE001 - names fall back to English
        _LOGGER.debug("Room type translations unavailable: %s", exc)
        return
    coordinator.room_type_names = {
        key[len(prefix):]: value for key, value in translations.items()
        if key.startswith(prefix)}
    # Weekday names for schedule entity names (#67).
    coordinator.weekday_names = {
        key[len(days):]: value for key, value in translations.items()
        if key.startswith(days)}
    # Fault messages in the user's language (FutuRazor, #74).
    coordinator.fault_names = {
        key[len(faults):]: value for key, value in translations.items()
        if key.startswith(faults)}


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Clear the experimental-robot notice when the robot is removed."""
    ir.async_delete_issue(hass, DOMAIN, f"experimental_robot_{entry.entry_id}")


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: DysonCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok
