"""Commandes du robot par leur nom (`vacuum_call_action`, `vacuum_set_property`) : une liste fermée.

L'amont lançait toute méthode du pilote qui porte ce nom : « disconnect » coupait le robot jusqu'au
redémarrage. Les actions et les propriétés du robot (énumérations du pilote) ne changent pas."""

from __future__ import annotations

import ast

from .tools import WORK, defined_names, edit, fail, regex_sub, replace_once

# Ce qui commande le robot, sans paramètre ou avec un texte.
ACTIONS = (
    "backup_map", "clear_low_water_warning", "clear_warning", "delete_dnd_task", "delete_map", "delete_scheduled_task",
    "delete_shortcut", "discard_temporary_map", "locate", "pause", "pause_washing", "reload_shortcuts",
    "replace_temporary_map", "request_map", "restore_map", "restore_map_from_file", "return_to_base",
    "save_temporary_map", "start", "start_draining", "start_drying", "start_dust_bag_drying", "start_fast_mapping",
    "start_mapping", "start_recleaning", "start_self_repairing", "start_self_wash_base", "start_station_cleaning",
    "start_washing", "stop", "stop_drying", "stop_dust_bag_drying", "toggle_drying", "toggle_dust_bag_drying",
    "toggle_washing",
)
# Réglages qui n'ont pas de propriété à leur nom, à une ou plusieurs valeurs simples.
SETTINGS = (
    "ai_detection", "auto_empty_mode", "carpet_avoidance", "carpet_type", "custom_carpet_cleaning",
    "custom_mopping_route", "dnd_tasks", "map_rotation", "mop_clean_frequency", "mop_pad_humidity", "obstacle_ignore",
    "off_peak_charging_config", "off_peak_charging_end", "off_peak_charging_start", "router_position",
    "segment_cleaning_mode", "segment_cleaning_route", "segment_cleaning_times", "segment_custom_mopping_route",
    "segment_floor_material", "segment_floor_material_direction", "segment_mop_pad_humidity", "segment_mop_pressure",
    "segment_mop_temperature", "segment_mop_type", "segment_name", "segment_order", "segment_suction_level",
    "segment_visibility", "segment_water_volume", "segment_wetness_level", "selected_map", "self_clean_area",
    "self_clean_time", "self_clean_value", "washing_mode",
)
# Le reste du pilote. Une méthode de l'amont qui n'est dans aucune liste arrête la synchro : elle est à classer.
OTHERS = (
    # Connexion, lecture, mise à jour, calcul.
    "action_mapping", "cloud_connected", "combine_group_value", "connect_cloud", "connect_device", "consumable_image",
    "device_connected", "disconnect", "get_ai_property", "get_auto_switch_property", "get_map", "get_map_for_render",
    "get_properties", "get_property", "get_status_properties", "history_map", "listen", "listen_error", "name",
    "obstacle_image", "property_mapping", "recovery_map", "recovery_map_file", "schedule_update", "split_group_value",
    "update", "update_map", "update_map_data", "update_map_data_async",
    # Envoi au robot, par lequel passe tout le reste.
    "call_action", "call_action_value", "call_shortcut_action", "call_shortcut_action_async", "call_stream_action",
    "call_stream_audio_action", "call_stream_property_action", "call_stream_video_action", "send_command",
    "set_ai_property", "set_auto_switch_property", "set_properties", "set_property", "set_property_value", "start_custom",
    # Commandes à plusieurs valeurs, ou à une liste : elles ont leur propre action, ou un écran de l'interface.
    "clean_segment", "clean_spot", "clean_zone", "follow_path", "go_to", "install_voice_pack", "merge_segments",
    "remote_control_move_step", "rename_map", "rename_shortcut", "set_carpet_area", "set_cleaning_sequence",
    "set_cleanset", "set_curtain", "set_custom_cleaning", "set_floor_material", "set_furniture", "set_hidden_segments",
    "set_low_lying_area", "set_mop_type", "set_predefined_points", "set_restricted_zone", "set_segment_type",
    "set_threshold", "set_virtual_threshold", "set_walls", "split_segments", "start_shortcut",
)
# Réglages qui ont une propriété à leur nom : le robot dit lui-même ceux qu'il a.
PROPERTIES = (
    "DreameVacuumProperty", "DreameVacuumAutoSwitchProperty", "DreameVacuumAIProperty", "DreameVacuumStrAIProperty",
)


def patch_by_name() -> None:
    edit(WORK / "dreame" / "device.py", closed_list)
    edit(WORK / "dreame" / "device.py", named_as_asked)


def closed_list(t: str) -> str:
    where = "dreame/device.py"
    methods = {name for name in members(t, "DreameVacuumDevice") if not name.startswith("_")}
    listed = {*ACTIONS, *(f"set_{name}" for name in SETTINGS), *OTHERS}
    if gone := sorted(listed - methods):
        fail(f"{where} : commandes disparues de l'amont : {gone}")
    types = (WORK / "dreame" / "types.py").read_text(encoding="utf-8")
    properties = {f"set_{name.lower()}" for owner in PROPERTIES for name in members(types, owner)}
    if new := sorted(methods - listed - properties):
        fail(f"{where} : nouvelles commandes de l'amont, à classer dans by_name.py : {new}")
    t = replace_once(
        t,
        "_LOGGER = logging.getLogger(__name__)\n",
        "_LOGGER = logging.getLogger(__name__)\n\n"
        "## Methods that vacuum_call_action and vacuum_set_property may call, besides the robot's own actions and\n"
        "## properties. Connection, updates and the like are not commands.\n"
        f"ACTIONS_BY_NAME = {as_set(ACTIONS)}\n"
        f"SETTINGS_BY_NAME = {as_set(SETTINGS)}\n",
        where,
    )
    t = replace_once(
        t,
        '            if hasattr(self, action) and not action.startswith("_"):\n'
        "                action_fn = getattr(self, action)\n"
        "            else:\n"
        "                action_fn = None\n",
        "            action_fn = getattr(self, action) if action in ACTIONS_BY_NAME else None\n",
        where,
    )
    t = replace_once(
        t,
        '            set_fn = "set_" + prop.lower()\n'
        "            if hasattr(self, set_fn):\n"
        "                set_fn = getattr(self, set_fn)\n"
        "            else:\n"
        "                set_fn = None\n"
        "\n"
        "            prop = prop.upper()\n",
        '            set_fn = getattr(self, "set_" + prop.lower(), None)\n'
        "            prop = prop.upper()\n",
        where,
    )
    return replace_once(
        t,
        "            elif set_fn is None:\n"
        '                raise InvalidActionException(key="invalid_value", parameter="property", value=prop)\n',
        "            elif prop.lower() not in SETTINGS_BY_NAME:\n"
        '                raise InvalidActionException(key="invalid_value", parameter="property", value=prop)\n',
        where,
    )


def named_as_asked(t: str) -> str:
    """Refus : le message cite le nom demandé. L'amont citait le numéro du réglage ou de l'action."""
    where = "dreame/device.py"
    t = replace_once(t, "            prop = prop.upper()\n", "            asked, prop = prop, prop.upper()\n", where)
    t = regex_sub(
        t,
        r'(?m)^( {16,}raise InvalidActionException\(key="invalid_value", parameter="property", value=)prop\)$',
        r"\1asked)",
        where,
        4,
        exact=True,
    )
    t = replace_once(
        t, "            action = action.upper()\n", "            asked, action = action, action.upper()\n", where
    )
    for line in (
        '                raise InvalidActionException(key="invalid_action", action=',
        '            raise InvalidActionException(key="action_call_failed", action=',
    ):
        t = replace_once(t, f"{line}action)\n", f"{line}asked)\n", where)
    return regex_sub(
        t,
        r'(raise InvalidActionException\(key="unknown_action", action=action)\)',
        r"\1.name.lower())",
        where,
        2,
        exact=True,
    )


def members(t: str, owner: str) -> list[str]:
    """Méthodes et valeurs d'une classe."""
    return [
        name
        for node in ast.parse(t).body
        if isinstance(node, ast.ClassDef) and node.name == owner
        for item in node.body
        for name in defined_names(item)
    ]


def as_set(names: tuple[str, ...]) -> str:
    return "frozenset(\n    {\n" + "".join(f'        "{name}",\n' for name in names) + "    }\n)"
