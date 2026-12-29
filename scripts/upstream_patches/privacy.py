"""Données privées : ce que l'intégration montre, enregistre dans l'historique de HA ou met dans ses
diagnostics (joints à des rapports publics). Pour le journal : logs.py."""

from __future__ import annotations

from .tools import WORK, drop, edit, prune_import, replace_once


def wifi_access_point(t: str) -> str:
    """Attribut `ap` : sans l'identifiant de la borne Wi-Fi (BSSID), qui situe le logement dans les
    bases publiques de points d'accès. L'interface montre le nom, le signal et l'adresse IP.
    Et sans `__repr__`, faux (il échouait) et jamais appelé."""
    t = replace_once(t, '                "bssid": ap.get("bssid"),\n', "", "dreame/device.py")
    return drop(t, "dreame/device.py", "DreameVacuumDeviceInfo.__repr__")


def backup_without_its_file(t: str) -> str:
    """Attribut `recovery_map_list` des caméras, lisible par tous : sans le nom du fichier du cloud, qui
    porte les identifiants du compte et du robot."""
    return replace_once(
        t,
        '                "map_type": self.map_type.name.replace("_", " ").title(),\n'
        '                "object_name": self.object_name,\n',
        '                "map_type": self.map_type.name.replace("_", " ").title(),\n',
        "dreame/types.py",
    )


def backup_named_after_its_floor(t: str) -> str:
    """Fichier d'une version de la carte, à télécharger depuis la caméra : nommé d'après son étage et sa date.
    L'amont lui donnait son nom dans le cloud, le même que ci-dessus."""
    where = "camera.py"
    t = replace_once(
        t,
        "            result, map_url, object_name = await camera.recovery_map_file(index)\n",
        "            result, file_name = await camera.recovery_map_file(index)\n",
        where,
    )
    t = replace_once(
        t,
        "                response.headers[\"Content-Disposition\"] = (\n"
        "                    f'attachment; filename={object_name.replace(\"/\", \"-\").replace(\".mb.tbz2\", \"\")}.mb.tbz2'\n"
        "                )\n",
        '                response.headers["Content-Disposition"] = f"attachment; filename={file_name}"\n',
        where,
    )
    return replace_once(
        t,
        "            if map_id:\n"
        "                return await self._try_call(self.device.recovery_map_file, map_id, index)\n"
        "        return (None, None, None)\n",
        "            saved_map = (self.device.status.map_data_list or {}).get(map_id)\n"
        "            if saved_map and len(saved_map.recovery_map_list or []) >= index:\n"
        "                ## Its name in the cloud carries the identifiers of the account and of the robot\n"
        "                date = saved_map.recovery_map_list[index - 1].date\n"
        '                file_name = f"map{saved_map.map_index}-{f\'{date:%Y-%m-%d_%H-%M}\' if date else index}.mb.tbz2"\n'
        "                file, _, _ = await self._try_call(self.device.recovery_map_file, map_id, index)\n"
        "                return file, file_name\n"
        "        return None, None\n",
        where,
    )


# Réglages du robot qui parlent du logement, du compte ou du réseau.
PRIVATE_PROPERTIES = (
    "SERIAL_NUMBER", "SHORTCUTS", "CUSTOM_OBSTACLES", "MAP_LIST", "RECOVERY_MAP_LIST", "WIFI_MAP", "CURRENT_CITY",
    "CUSTOM_WAKE_UP_WORD", "SABBATH_CITY_CODE", "OBSTACLE_VIDEOS", "OBSTACLE_VIDEO_DATA", "STAIRCASE_LAYOUT",
    "MATTER_QR_CODE", "WIFI_INFO", "STREAM_STATUS", "STREAM_PROPERTY",
)


def private_properties(t: str) -> str:
    """Leur liste, à côté des autres listes de réglages : le journal et les diagnostics la suivent."""
    names = "".join(f"        DreameVacuumProperty.{name},\n" for name in PRIVATE_PROPERTIES)
    return replace_once(
        t,
        "\n\nREAD_ONLY_PROPERTIES: Final = [\n",
        "\n\n## Home, account or network of the user: neither logged nor in the diagnostics\n"
        f"PRIVATE_PROPERTIES: Final = frozenset(\n    {{\n{names}    }}\n)\n"
        "\n\nREAD_ONLY_PROPERTIES: Final = [\n",
        "dreame/types.py",
    )


def unrecorded_map(t: str) -> str:
    """Caméras de la carte : aucun attribut dans l'historique. L'amont en excluait une partie ; murs,
    zones interdites, meubles, obstacles et base allaient dans la base de données et ses sauvegardes."""
    where = "camera.py"
    t = replace_once(t, "from .recorder import CAMERA_UNRECORDED_ATTRIBUTES\n", "", where)
    t = replace_once(
        t,
        "from homeassistant.const import STATE_UNAVAILABLE, CONTENT_TYPE_MULTIPART\n",
        "from homeassistant.const import MATCH_ALL, STATE_UNAVAILABLE, CONTENT_TYPE_MULTIPART\n",
        where,
    )
    return replace_once(
        t,
        "    _unrecorded_attributes = frozenset(CAMERA_UNRECORDED_ATTRIBUTES)\n",
        "    _unrecorded_attributes = frozenset({MATCH_ALL})\n",
        where,
    )


def unrecorded_wifi(t: str) -> str:
    """Aspirateur : le Wi-Fi (nom, signal, adresse IP) n'est plus enregistré à chaque variation du
    signal. Le reste du fichier servait à une fonction que HA n'appelle plus."""
    where = "recorder.py"
    t = drop(t, where, "CAMERA_UNRECORDED_ATTRIBUTES", "exclude_attributes")
    t = replace_once(t, "from homeassistant.core import callback\n\n", "", where)
    t = replace_once(
        t,
        "\n\nVACUUM_UNRECORDED_ATTRIBUTES = {\n",
        "\nfrom .dreame.const import ATTR_AP\n\nVACUUM_UNRECORDED_ATTRIBUTES = {\n    ATTR_AP,\n",
        where,
    )
    return prune_import(t, ".dreame", where)


def diagnostics_without_places(t: str) -> str:
    """Diagnostics : ni la ville, le Wi-Fi, les fichiers des cartes (leur nom porte les identifiants du
    compte et du robot), ni les noms donnés aux pièces, aux étages, aux raccourcis et aux zones."""
    where = "diagnostics.py"
    t = replace_once(
        t,
        "EXCLUDED_KEYS = [\n",
        "EXCLUDED_KEYS = [\n    *(prop.name for prop in PRIVATE_PROPERTIES),\n",
        where,
    )
    # Déjà dans PRIVATE_PROPERTIES.
    for name in ("SERIAL_NUMBER", "WIFI_MAP", "MATTER_QR_CODE", "STREAM_STATUS"):
        t = replace_once(t, f'    "{name}",\n', "", where)
    t = replace_once(t, '    "object_name",\n', '    "maps",\n    "obj_name",\n    "object_name",\n', where)
    t = replace_once(
        t, '    "password",\n', '    "password",\n    "rooms",\n    "selected_map",\n    "shortcuts",\n', where
    )
    t = replace_once(
        t,
        "    DreameVacuumAutoSwitchProperty,\n    DreameVacuumProperty,\n    DreameVacuumStrAIProperty,\n)\n",
        "    DreameVacuumAutoSwitchProperty,\n    DreameVacuumProperty,\n    DreameVacuumStrAIProperty,\n)\n"
        "from .dreame.types import PRIVATE_PROPERTIES\n",
        where,
    )
    t = replace_once(
        t,
        "        if device_id is not None and registry_entry.device_id != device_id:\n            continue\n",
        "        if device_id is not None and registry_entry.device_id != device_id:\n            continue\n"
        '        if "_cleaning_zone_" in registry_entry.unique_id:\n'
        "            continue  # The identifier of its button carries the name given to the zone\n",
        where,
    )
    return replace_once(
        t,
        "for key in ('\"object_name\"', '\"mapobj\"', *packed)",
        "for key in ('\"object_name\"', '\"obj_name\"', '\"mapobj\"', *packed)",
        where,
    )


MAPS_IN_FIGURES = '''# Of a map: what helps to understand a problem without showing the home.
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


'''


def diagnostics_without_plan(t: str) -> str:
    """Diagnostics : les cartes en chiffres. L'amont y mettait les cartes entières (en direct, enregistrées,
    sauvegardes, derniers nettoyages), compressées : le plan du logement et le nom des pièces."""
    where = "diagnostics.py"
    t = drop(t, where, "_map_payloads")
    t = replace_once(t, 'EXCLUDED_MAP_KEYS = ["path", "small_path"]\n\n\n', "\n", where)
    t = replace_once(t, "def _entry_details(", f"{MAPS_IN_FIGURES}def _entry_details(", where)
    t = replace_once(
        t,
        "    try:\n"
        "        map_data = await hass.async_add_executor_job(_map_payloads, device)\n"
        "    except Exception as ex:\n"
        "        map_data = _failure(ex)\n",
        "",
        where,
    )
    return replace_once(t, '        "map_data": map_data,\n', '        "maps": _section(_maps, device),\n', where)


def patch_privacy() -> None:
    edit(WORK / "dreame" / "device.py", wifi_access_point)
    edit(WORK / "dreame" / "types.py", lambda t: private_properties(backup_without_its_file(t)))
    edit(WORK / "camera.py", lambda t: backup_named_after_its_floor(unrecorded_map(t)))
    edit(WORK / "recorder.py", unrecorded_wifi)
    edit(WORK / "diagnostics.py", lambda t: diagnostics_without_plan(diagnostics_without_places(t)))
