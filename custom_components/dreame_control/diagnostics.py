"""Diagnostics support for Dreame Vacuum."""

from __future__ import annotations

import base64
import traceback
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Any

from homeassistant.components.vacuum import DATA_COMPONENT
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.util import dt as dt_util

from .const import LOGGER
from .dreame import (
    DreameVacuumAutoSwitchProperty,
    DreameVacuumProperty,
    DreameVacuumStrAIProperty,
)
from .dreame.types import PRIVATE_PROPERTIES

EXCLUDED_KEYS = [
    *(prop.name for prop in PRIVATE_PROPERTIES),
    "ap",
    "auth_key",
    "did",
    "dvc_key",
    "host",
    "last_updated_time",
    "mac",
    "maps",
    "obj_name",
    "object_name",
    "password",
    "rooms",
    "selected_map",
    "shortcuts",
    "token",
    "username",
]


def _get(target: Any, name: str, default: Any = None) -> Any:
    if target is None:
        return default
    try:
        return getattr(target, name, default)
    except Exception as ex:
        return f"<{type(ex).__name__}: {ex}>"


def _sanitize(value: Any, seen: set[int] | None = None) -> Any:
    if isinstance(value, Enum):
        value = value.value if isinstance(value.value, (bool, int, float, str)) else value.name
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return str(value)
    if seen is None:
        seen = set()
    marker = id(value)
    if marker in seen:
        return f"<recursive {type(value).__name__}>"
    seen.add(marker)
    try:
        if isinstance(value, dict):
            return {str(k): _sanitize(v, seen) for k, v in value.items() if str(k) not in EXCLUDED_KEYS}
        if isinstance(value, (list, tuple, set, frozenset)):
            return [_sanitize(v, seen) for v in value]
        as_dict = getattr(value, "as_dict", None)
        if callable(as_dict):
            try:
                return _sanitize(as_dict(), seen)
            except Exception:
                LOGGER.debug("Value left as it is in the diagnostics", exc_info=True)
        if hasattr(value, "__dict__"):
            return {
                k: _sanitize(v, seen)
                for k, v in vars(value).items()
                if not k.startswith("_") and k not in EXCLUDED_KEYS
            }
    finally:
        seen.discard(marker)
    return repr(value)


def _entities(hass: HomeAssistant, entry: ConfigEntry, device: Any, device_id: str | None = None) -> dict[str, Any]:
    mirrors: dict[str, Any] = {}
    data = _get(device, "data")
    if isinstance(data, dict):
        names = {prop.value: prop.name.lower() for prop in DreameVacuumProperty}
        for did, value in data.items():
            did_value = did.value if isinstance(did, Enum) else did
            if did_value in names:
                mirrors[names[did_value]] = value
    for source in ("auto_switch_data", "ai_data"):
        parsed = _get(device, source)
        if isinstance(parsed, dict):
            for key, value in parsed.items():
                mirrors[str(key).lower()] = value
    capability_list = _get(_get(device, "capability"), "list")
    status = _get(device, "status")
    status_type = type(status)
    component = hass.data.get(DATA_COMPONENT)
    registry = er.async_get(hass)
    registry_entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    vacuum: dict[str, Any] = {}
    disabled: list[str] = []
    availability: dict[str, bool] = {}
    for registry_entry in registry_entries:
        if device_id is not None and registry_entry.device_id != device_id:
            continue
        if "_cleaning_zone_" in registry_entry.unique_id:
            continue  # The identifier of its button carries the name given to the zone
        if _get(registry_entry, "disabled_by") is not None or _get(registry_entry, "hidden_by") is not None:
            disabled.append(registry_entry.entity_id)
            continue
        state = hass.states.get(registry_entry.entity_id)
        usable = state is not None and state.state != STATE_UNAVAILABLE
        availability[registry_entry.entity_id] = usable
        if usable and registry_entry.entity_id.split(".")[0] == Platform.VACUUM:
            attributes = _get(
                component.get_entity(registry_entry.entity_id) if component is not None else None,
                "extra_state_attributes",
            )
            if not isinstance(attributes, dict):
                own = set(_get(status, "attributes") or {})
                attributes = {k: v for k, v in state.attributes.items() if k in own}
            computed: dict[str, Any] = {"entity_id": registry_entry.entity_id}
            for key, value in attributes.items():
                if key.endswith("_list"):
                    continue
                if isinstance(value, str) and hasattr(status_type, f"{key}_name"):
                    continue
                if capability_list is not None and value == capability_list:
                    continue
                mirror = mirrors.get(key)
                if mirror is not None:
                    if type(value) is type(mirror) and value == mirror:
                        continue
                    if (
                        isinstance(value, bool)
                        and isinstance(mirror, int)
                        and not isinstance(mirror, bool)
                        and value == (mirror > 0)
                    ):
                        continue
                computed[key] = value
            vacuum = computed
    details: dict[str, Any] = {}
    if vacuum:
        details["vacuum"] = vacuum
    if disabled:
        details["disabled"] = disabled
    if availability:
        details["availability"] = availability
    return details


def _capabilities(device: Any) -> list[str] | None:
    capability = _get(device, "capability")
    if capability is None:
        return None
    return sorted(
        name.upper() for name in dir(capability) if not name.startswith("_") and _get(capability, name) is True
    )


def _device_details(device: Any) -> dict[str, Any] | None:
    if device is None:
        return None
    serial = _get(_get(device, "status"), "serial_number")
    return {
        "model": _get(_get(device, "info"), "model"),
        "serial_number": serial[:7] + "*" * len(serial[7:]) if isinstance(serial, str) else serial,
    }


def _properties(device: Any) -> dict[str, Any] | None:
    data = _get(device, "data")
    if not isinstance(data, dict):
        return None
    requested = {prop.value for prop in (_get(device, "_default_properties") or DreameVacuumProperty)}
    packed = tuple(
        f'"{prop.value}"'
        for group in (DreameVacuumAutoSwitchProperty, DreameVacuumStrAIProperty)
        for prop in group
        if isinstance(prop.value, str)
    )
    names = {prop.value: prop.name for prop in DreameVacuumProperty}
    properties: dict[str, Any] = {}
    for did, value in data.items():
        did_value = did.value if isinstance(did, Enum) else did
        if did_value not in requested or did_value == DreameVacuumProperty.CLEANING_PROGRESS_INFO.value:
            continue
        if isinstance(value, str) and any(key in value for key in ('"object_name"', '"obj_name"', '"mapobj"', *packed)):
            continue
        if isinstance(did_value, int):
            properties[names.get(did_value, f"UNKNOWN_{did_value}")] = value
        else:
            properties[str(did_value)] = value
    for source in ("auto_switch_data", "ai_data"):
        parsed = _get(device, source)
        if isinstance(parsed, dict):
            properties.update(parsed)
    cleaning_progress_info = _get(_get(device, "status"), "cleaning_progress_info")
    if cleaning_progress_info is not None:
        properties[DreameVacuumProperty.CLEANING_PROGRESS_INFO.name] = (
            cleaning_progress_info.as_dict()
            if callable(getattr(cleaning_progress_info, "as_dict", None))
            else cleaning_progress_info
        )
    return dict(sorted(properties.items()))


# Of a map: what helps to understand a problem without showing the home.
MAP_VALUES = (
    "version", "frame_id", "frame_type", "saved_map_status", "rotation", "docked", "empty_map", "temporary_map",
    "restored_map", "recovery_map",
)
MAP_LISTS = (
    "segments", "no_go_areas", "no_mopping_areas", "virtual_walls", "virtual_thresholds", "ramps", "cliffs", "curtains",
    "carpets", "low_lying_areas", "furnitures", "obstacles", "predefined_points", "recovery_map_list",
)


def _map_figures(map_data: Any) -> dict[str, Any] | None:
    if map_data is None:
        return None
    dimensions = _get(map_data, "dimensions")
    return {
        **{name: _get(map_data, name) for name in MAP_VALUES},
        "size": [_get(dimensions, name) for name in ("width", "height", "grid_size")],
        "counts": {name: len(found) for name in MAP_LISTS if (found := _get(map_data, name))},
    }


def _maps(device: Any) -> dict[str, Any] | None:
    """Maps in figures: this file is attached to public reports, the plan of the home stays out of it."""
    manager = _get(device, "_map_manager")
    if manager is None:
        return None
    return {
        "current": _map_figures(_get(manager, "_map_data")),
        "saved": {str(k): _map_figures(v) for k, v in (_get(manager, "_saved_map_data") or {}).items()},
    }


def _entry_details(entry: ConfigEntry) -> dict[str, Any]:
    return {
        "data": dict(entry.data),
        "options": dict(_get(entry, "options") or {}),
    }


def _failure(ex: Exception) -> dict[str, Any]:
    return {
        "diagnostics_error": f"{type(ex).__name__}: {ex}",
        "diagnostics_traceback": traceback.format_exc().splitlines(),
    }


def _section(builder: Any, *args: Any) -> Any:
    try:
        return _sanitize(builder(*args))
    except Exception as ex:
        return _failure(ex)


async def _async_diagnostics(hass: HomeAssistant, entry: ConfigEntry, device_id: str | None = None) -> dict[str, Any]:
    coordinator = getattr(entry, "runtime_data", None)  # Absent when the robot was never reached
    device = _get(coordinator, "device")
    return {
        "generated_at": dt_util.utcnow().isoformat(),
        "device": _section(_device_details, device),
        "entry": _section(_entry_details, entry),
        "capabilities": _section(_capabilities, device),
        "properties": _section(_properties, device),
        "entities": _section(_entities, hass, entry, device, device_id),
        "maps": _section(_maps, device),
    }


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    return await _async_diagnostics(hass, entry)


async def async_get_device_diagnostics(hass: HomeAssistant, entry: ConfigEntry, device: DeviceEntry) -> dict[str, Any]:
    """Return diagnostics for a device."""
    return await _async_diagnostics(hass, entry, device.id)
