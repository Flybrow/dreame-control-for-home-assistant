"""Commande refusée par le robot, ou restée sans réponse : l'action de Home Assistant échoue, toujours.

Annoncée réussie, elle ferait croire à l'utilisateur, ou à son automatisation, que le robot a obéi. Ce qui
s'affiche redevient ce qu'il était. Et l'inverse : acceptée, elle n'est jamais une erreur."""

import asyncio
import base64
import copy
import itertools
import json
import logging
import threading
from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest
import voluptuous as vol
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_component import DATA_INSTANCES

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame.exceptions import DeviceException
from custom_components.dreame_control.dreame.types import (
    SEGMENT_TYPE_CODE_TO_NAME,
    DreameVacuumDustBagDryingStatus as DustBag,
    DreameVacuumProperty as P,
    DreameVacuumSelfWashBaseStatus as Base,
    RecoveryMapInfo,
    Wall,
)

from .simulated_robot import VALUES, simulated, started

VACUUM = "vacuum.robot"
# Robot sans base de lavage, avec base de lavage, et l'un des derniers.
MODELS = pytest.mark.parametrize("model", ["p2029", "r2205", "r2538a"])
NO = pytest.mark.parametrize("answer", [-1, None], ids=["refused", "unanswered"])
SETTINGS = ("select", "number", "time", "switch")  # Interrupteurs en dernier : éteints, ils en cachent d'autres
SHORTCUTS = [{"id": 32, "name": base64.b64encode(b"Salon").decode(), "state": "2"}]
LINE, SQUARE, INSIDE = [0, 0, 500, 0], [0, 0, 500, 500], {"x": 1500, "y": 500}
ACTIONS = [
    # Cartes et pièces.
    (DOMAIN, "vacuum_request_map", {}),
    (DOMAIN, "vacuum_rename_map", {"map_id": 1, "map_name": "Rez-de-chaussée"}),
    (DOMAIN, "vacuum_backup_map", {"map_id": 1}),
    (DOMAIN, "vacuum_merge_segments", {"map_id": 1, "segments": [1, 2]}),
    (DOMAIN, "vacuum_split_segments", {"map_id": 1, "segment": 1, "line": LINE}),
    (DOMAIN, "vacuum_rename_segment", {"segment_id": 1, "segment_name": "Salon"}),
    (DOMAIN, "vacuum_set_segment_type", {"type": {"1": [2, 0, ""]}}),
    (DOMAIN, "vacuum_set_hidden_segments", {"segments": [3]}),
    (DOMAIN, "vacuum_set_mop_type", {"mop_type": {"1": "A"}}),
    (DOMAIN, "vacuum_set_cleaning_sequence", {"cleaning_sequence": [3, 2, 1]}),
    (DOMAIN, "vacuum_set_custom_cleaning", {"segment_id": [1, 2, 3], "suction_level": [2] * 3, "water_volume": [1] * 3, "repeats": [2] * 3}),
    (DOMAIN, "vacuum_set_floor_material", {"material": {"1": [2, 0], "2": [2, 0]}}),
    (DOMAIN, "vacuum_set_restricted_zone", {"walls": [LINE], "zones": [SQUARE], "no_mops": []}),
    (DOMAIN, "vacuum_set_carpet_area", {"carpets": [SQUARE]}),
    (DOMAIN, "vacuum_set_virtual_threshold", {"virtual_thresholds": [LINE]}),
    (DOMAIN, "vacuum_set_threshold", {"passable_thresholds": [LINE]}),
    (DOMAIN, "vacuum_set_furniture", {"furnitures": []}),
    (DOMAIN, "vacuum_set_curtain", {"curtains": [LINE]}),
    (DOMAIN, "vacuum_set_predefined_points", {"points": [[1500, 500]]}),
    (DOMAIN, "vacuum_set_router_position", {"x": 500, "y": 500}),
    (DOMAIN, "vacuum_set_walls", {"walls": {"1": [[*LINE, *LINE, 0, 0, 0]]}, "doors": []}),
    (DOMAIN, "vacuum_select_map", {"map_id": 2}),
    (DOMAIN, "vacuum_delete_map", {"map_id": 2}),
    (DOMAIN, "vacuum_restore_map_from_file", {"file_url": "http://x/y.bin"}),
    # Réglages, consommables, raccourcis, voix.
    ("vacuum", "locate", {}),
    ("vacuum", "set_fan_speed", {"fan_speed": "turbo"}),
    (DOMAIN, "vacuum_install_voice_pack", {"lang_id": "DE", "url": "http://x/y.tar.gz", "md5": "0" * 32, "size": 100}),
    (DOMAIN, "vacuum_reset_consumable", {"consumable": "main_brush"}),
    (DOMAIN, "vacuum_rename_shortcut", {"shortcut_id": 32, "shortcut_name": "Cuisine"}),
    (DOMAIN, "vacuum_set_property", {"key": "volume", "value": 20}),
    (DOMAIN, "vacuum_set_property", {"key": "child_lock", "value": 0}),
    (DOMAIN, "vacuum_set_property", {"key": "auto_drying", "value": 0}),
    (DOMAIN, "vacuum_set_property", {"key": "ai_pet_detection", "value": 0}),
    # Déplacements et nettoyages.
    (DOMAIN, "vacuum_remote_control_move_step", {"velocity": 100, "rotation": 0}),
    ("vacuum", "start", {}),
    ("vacuum", "pause", {}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_clean_segment", {"segments": [1]}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_clean_zone", {"zone": SQUARE, "suction_level": 2, "water_volume": 1}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_clean_spot", {"points": [100, 100], "suction_level": 3, "water_volume": 2}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_goto", INSIDE),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_follow_path", {"points": [[1500, 500]]}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_start_shortcut", {"shortcut_id": 32}),
    ("vacuum", "stop", {}),
    ("vacuum", "return_to_base", {}),
    (DOMAIN, "vacuum_call_action", {"key": "start_mapping"}),
    ("vacuum", "stop", {}),
    (DOMAIN, "vacuum_delete_shortcut", {"shortcut_id": 32}),
]
# Essayées ailleurs, avec ce qu'il leur faut : nouvelle carte à garder ou non (test_robot_refusals), version de
# carte, obstacle et tapis du robot (test_upstream_*), zone nommée (test_cleaning_zones).
ELSEWHERE = {
    "vacuum_save_temporary_map", "vacuum_discard_temporary_map", "vacuum_replace_temporary_map", "vacuum_restore_map",
    "vacuum_set_obstacle_ignore", "vacuum_set_carpet_type", "vacuum_set_custom_carpet_cleaning",
    "vacuum_clean_named_zone",
}
# Ce que le modèle n'a pas : dit tout de suite, rien n'est envoyé.
ABSENT = {
    "p2029": {"vacuum_set_hidden_segments", "vacuum_set_mop_type", "vacuum_set_predefined_points", "vacuum_follow_path"},
    "r2205": {"vacuum_set_hidden_segments", "vacuum_set_mop_type", "vacuum_set_predefined_points", "vacuum_follow_path"},
    "r2538a": {"vacuum_set_mop_type", "vacuum_follow_path"},
}
NOT_NOW = {"button.robot_start_fast_mapping"}  # Serpillière en place
# Modifications faites depuis l'interface. La sauvegarde d'avant a ses essais (test_robot_ops).
PANEL = [
    ("restrictions/save", {"walls": [LINE], "zones": [SQUARE], "no_mops": []}),
    ("map_objects/save", {"carpets": [SQUARE], "deleted_carpets": [], "skip_backup": True}),
    ("map_objects/save", {"virtual_thresholds": [LINE], "skip_backup": True}),
    ("map_objects/save", {"furnitures": [], "skip_backup": True}),
    ("map_objects/save", {"curtains": [LINE], "skip_backup": True}),
    ("rooms/settings", {"setting": "floor_material", "material": {"1": [2, 0]}}),
    ("rooms/settings", {"setting": "cleaning_sequence", "segments": [3, 2, 1]}),
    ("rooms/edit", {"op": "rename", "segment": 1, "name": "Salon"}),
    ("rooms/edit", {"op": "split", "segment": 1, "line": LINE, "skip_backup": True}),
    ("rooms/edit", {"op": "merge", "segments": [2, 3], "skip_backup": True}),
    ("maps/action", {"op": "rename", "name": "Étage"}),
    ("maps/action", {"op": "select"}),
    ("maps/action", {"op": "delete"}),
    ("robot_schedule/save", {"task": {"enabled": True, "time": "09:00", "days": "0111110", "once": False, "map_id": 1, "suction": 2, "water": 3, "rooms": []}}),
    ("robot_schedule/toggle", {"schedule_id": 1, "enabled": False}),
    ("robot_schedule/delete", {"schedule_id": 1}),
]


@asynccontextmanager
async def robot(hass, model):
    """Robot en service, avec tous ses réglages (ceux désactivés compris) et une carte où tout se modifie."""
    values = {P.SHORTCUTS: json.dumps(SHORTCUTS), P.SELF_WASH_BASE_STATUS: 0}
    with patch.dict(VALUES, values), simulated(hass, floors=2, rooms=3, model=model) as made:
        entry = await started(hass)
        registry = er.async_get(hass)
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.disabled_by:
                registry.async_update_entity(entity.entity_id, disabled_by=None)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        device = made[-1]
        for data in (*device._map_manager._saved_map_data.values(), device._map_manager._map_data):
            data.carpets, data.curtains, data.furniture_version = [], [], 1
            data.virtual_thresholds = data.passable_thresholds = data.impassable_thresholds = []
            data.walls, data.doors = {1: [Wall(*LINE, *LINE, 0)]}, []
            for room in data.segments.values():
                room.floor_material, room.floor_material_direction = 0, 0
        await hass.async_add_executor_job(device.reload_shortcuts, True)
        try:
            yield device
        finally:
            assert await hass.config_entries.async_unload(entry.entry_id)
            # Carte redessinée 0,2 s après un changement : ce minuteur finit après le déchargement.
            for timer in threading.enumerate():
                if getattr(getattr(timer, "function", None), "__name__", "") == "_refresh_map":
                    await hass.async_add_executor_job(timer.join, 5)


def changes(hass):
    """Pour chaque réglage, l'action qui en change la valeur, d'après son état au moment où vient son tour."""
    for entity in entities(hass, *SETTINGS):
        domain, data = entity.platform.domain, {}
        if domain == "switch":
            action = "turn_off" if entity.is_on else "turn_on"
        elif domain == "select":
            others = [option for option in entity.options if option != entity.current_option]
            if not others:
                continue
            action, data = "select_option", {"option": others[0]}
        elif domain == "number":
            low, high = entity.min_value, entity.max_value
            action, data = "set_value", {"value": high if entity.value == low else low}
        else:
            action, data = "set_value", {"time": "11:11:00" if "start" in entity.entity_id else "12:12:00"}
        yield domain, action, {"entity_id": entity.entity_id, **data}


def commands(hass):
    """Toutes les actions, puis tous les boutons."""
    for domain, action, data in ACTIONS:
        yield domain, action, {"entity_id": VACUUM, **data}
    for entity in entities(hass, "button"):
        yield "button", "press", {"entity_id": entity.entity_id}


def entities(hass, *domains):
    """Entités disponibles au moment où vient leur tour (Home Assistant n'appelle pas les autres)."""
    for domain in domains:
        for entity in sorted(hass.data[DATA_INSTANCES][domain].entities, key=lambda entity: entity.entity_id):
            if entity.available:
                yield entity


def starting_point(hass, device):
    """Remet le robot comme il est maintenant : un réglage changé en rend d'autres indisponibles."""
    maps = [*device._map_manager._saved_map_data.values(), device._map_manager._map_data]
    values = [device.data, device.auto_switch_data, device.ai_data, *(vars(room) for data in maps for room in data.segments.values())]
    saved = copy.deepcopy([values, [data.cleanset for data in maps]])

    def back():
        before, cleansets = copy.deepcopy(saved)
        for now, then in zip(values, before, strict=True):
            now.clear()
            now.update(then)
        for data, cleanset in zip(maps, cleansets, strict=True):
            data.cleanset = cleanset
        next(entities(hass, "vacuum")).coordinator.async_update_listeners()  # Les entités en gardent une copie

    return back


def settings_of(device):
    """Tout ce que les entités montrent des réglages et de l'état du robot."""
    return copy.deepcopy([device.data, device.auto_switch_data, device.ai_data])


async def outcomes(hass, device, calls, afterwards=lambda: None):
    """Ce que Home Assistant annonce réussi, et ce qu'il dit refusé : {nom: le robot en a-t-il reçu l'ordre}."""
    done, failed, orders = {}, {}, device._protocol.orders
    for domain, action, data in calls:
        name = data["entity_id"] if domain in (*SETTINGS, "button") else " ".join([action, data.get("key", "")]).strip()
        orders.clear()
        device._map_select_time = None  # Pas les 5 s laissées au robot après un changement d'étage
        before = settings_of(device)
        try:
            await hass.services.async_call(domain, action, data, blocking=True)
        except HomeAssistantError:
            failed[name] = bool(orders)
            if device._protocol.answer != 0:  # Sinon, les commandes d'avant ont changé des choses, qu'il redonne
                assert settings_of(device) == before, name
        else:
            done[name] = bool(orders)
        afterwards()
    return done, failed


@MODELS
@NO
async def test_a_refused_setting_is_a_failure(hass, model, answer):
    async with robot(hass, model) as device:
        device._protocol.answer = answer
        settings = {data["entity_id"] for _, _, data in changes(hass)}
        done, failed = await outcomes(hass, device, changes(hass), starting_point(hass, device))
    assert not done
    assert len(failed) >= 50 and settings <= set(failed)
    assert all(failed.values())  # Refusés par le robot, pas avant de l'atteindre


CARPETS = (P.CARPET_RECOGNITION, P.CARPET_BOOST, P.CARPET_CLEANING)


@pytest.mark.parametrize(
    ("refused", "never_read", "fails"),
    [
        ([P.CARPET_CLEANING], [], "CARPET_CLEANING"),
        ([P.CARPET_RECOGNITION], [], "CARPET_RECOGNITION"),
        ([P.CARPET_BOOST], [P.CARPET_BOOST], None),
        (CARPETS, [P.CARPET_BOOST], "CARPET_RECOGNITION"),
    ],
    ids=["celui demandé", "un autre", "un que le modèle n'a pas", "tous"],
)
async def test_settings_sent_together_have_an_answer_each(hass, caplog, refused, never_read, fails):
    """Seule la première réponse était lue : le réglage demandé, envoyé en dernier, passait pour accepté. Ceux que le
    robot accepte restent, ceux qu'il refuse reprennent leur valeur."""
    async with robot(hass, "r2538a") as device:
        before = {P.CARPET_RECOGNITION: 0, P.CARPET_BOOST: 0, P.CARPET_CLEANING: 1}
        device.data.update({prop.value: None if prop in never_read else value for prop, value in before.items()})
        wanted = dict(zip(CARPETS, (1, 1, 7), strict=True))
        mapping = device.property_mapping
        device._protocol.refused = {(mapping[prop]["siid"], mapping[prop]["piid"]) for prop in refused}
        if fails:
            with pytest.raises(DeviceException) as failure:
                await hass.async_add_executor_job(device.set_properties, wanted)
            assert failure.value.translation_placeholders["parameter"] == fails
        else:
            await hass.async_add_executor_job(device.set_properties, wanted)
            assert "Property CARPET_BOOST not updated: code -1" in caplog.text  # Dit au journal seulement
        for prop in CARPETS:
            kept = prop in refused and prop not in never_read
            assert device.get_property(prop) == (before if kept else wanted)[prop], prop


@MODELS
async def test_an_accepted_setting_is_not_a_failure(hass, model):
    async with robot(hass, model) as device:
        settings = {data["entity_id"] for _, _, data in changes(hass)}
        done, failed = await outcomes(hass, device, changes(hass), starting_point(hass, device))
    assert not failed
    assert len(done) >= 50 and settings <= set(done)
    assert all(done.values())


@MODELS
@NO
async def test_a_refused_command_is_a_failure(hass, model, answer):
    async with robot(hass, model) as device:
        device._protocol.answer = answer
        done, failed = await outcomes(hass, device, commands(hass))
    assert not done
    assert {name for name, sent in failed.items() if not sent} - NOT_NOW == ABSENT[model]


@MODELS
async def test_an_accepted_command_is_not_a_failure(hass, model):
    async with robot(hass, model) as device:
        done, failed = await outcomes(hass, device, commands(hass))
    assert set(failed) - NOT_NOW == ABSENT[model]
    assert all(done.values())


def panel(hass, user):
    """L'interface : envoie une commande, rend la réponse."""
    messages: asyncio.Queue = asyncio.Queue()
    connection = ActiveConnection(logging.getLogger(__name__), hass, messages.put_nowait, user, None, None)
    entry_id = hass.config_entries.async_entries(DOMAIN)[0].entry_id
    number = itertools.count(1)

    async def ask(command, data):
        extra = {} if command.startswith("robot_schedule/") else {"map_id": 1}
        connection.async_handle({"id": next(number), "type": f"dreame_control/{command}", "entry_id": entry_id, **extra, **data})
        message = await asyncio.wait_for(messages.get(), 30)
        return message if isinstance(message, dict) else json.loads(message)

    return ask


@MODELS
@pytest.mark.parametrize("answer", [0, -1, None], ids=["accepted", "refused", "unanswered"])
async def test_the_panel_tells_what_the_robot_answered(hass, hass_admin_user, monkeypatch, model, answer):
    monkeypatch.setitem(VALUES, P.SCHEDULE, "1-1-20:09-1111111-1-0-3-3-0")
    async with robot(hass, model) as device:
        device._protocol.answer = answer
        ask = panel(hass, hass_admin_user)
        for command, data in PANEL:
            before = settings_of(device)
            message = await ask(command, data)
            if answer == 0:
                assert message["success"], (command, data, message)
                assert (message["result"] or {}).get("confirmed", True), (command, data, message)
            else:
                assert message.get("error", {}).get("code") == "refused", (command, data, message)
                assert settings_of(device) == before, command


@pytest.mark.parametrize("refusal", [-1, None, "this one only"], ids=["refused", "unanswered", "floor accepted"])
async def test_a_refused_restore_can_be_asked_again(hass, hass_admin_user, refusal):
    """L'état restait « en cours » quand le robot ne répondait pas : la demande suivante était refusée avant
    d'être envoyée. Version d'un autre étage : l'interface revient à celui d'avant ; après l'action de Home
    Assistant, la carte affichée est toujours celle de l'étage où est le robot."""
    async with robot(hass, "r2205") as device:
        version = RecoveryMapInfo(2, 1, None, "version.gz", "backup", 1)
        device.status.map_data_list[2].recovery_map_list = [version]
        device.recovery_map_file = lambda *_: (b"x", "https://files.example/x", "backup")
        ask, before = panel(hass, hass_admin_user), settings_of(device)

        def shown():
            return device.status.selected_map.map_id, device.status.current_map.saved_map_id

        if refusal == "this one only":
            mapping = device.property_mapping[P.MAP_RECOVERY]
            device._protocol.refused = {(mapping["siid"], mapping["piid"])}
        else:
            device._protocol.answer = refusal
        for _ in range(2):
            device._protocol.orders.clear()
            message = await ask("maps/action", {"op": "restore", "map_id": 2, "index": 1, "skip_backup": True})
            assert message.get("error", {}).get("code") == "refused", message
            assert device._protocol.orders
            assert settings_of(device) == before
            assert shown() == (1, 1)
        with pytest.raises(HomeAssistantError):
            action = {"entity_id": VACUUM, "map_id": 2, "recovery_map_index": 1}
            await hass.services.async_call(DOMAIN, "vacuum_restore_map", action, blocking=True)
        assert shown() == ((2, 2) if refusal == "this one only" else (1, 1))
        assert settings_of(device) == before


@pytest.mark.parametrize("answer", [0, -1, None], ids=["accepted", "refused", "unanswered"])
@pytest.mark.parametrize(
    ("start", "running", "orders"),
    [
        ("start_drying", {P.DUST_BAG_DRYING_STATUS: DustBag.DRYING}, ["14,0", "3,1"]),
        ("start_dust_bag_drying", {P.SELF_WASH_BASE_STATUS: Base.DRYING}, ["3,0", "14,1"]),
    ],
    ids=["mop", "dust bag"],
)
async def test_a_drying_waits_for_the_other_to_stop(hass, answer, start, running, orders):
    """Serpillière et sac : l'un arrête l'autre d'abord. Arrêt refusé : celui demandé s'affichait en cours."""
    async with robot(hass, "r2538a") as device:
        device.capability.dust_bag_drying = True
        others = (P.AUTO_EMPTY_STATUS, P.DUST_BAG_STATUS, P.DUST_BOX_STATUS)
        idle = dict.fromkeys((P.SELF_WASH_BASE_STATUS, P.DUST_BAG_DRYING_STATUS, *others), 0)
        device.data.update({prop.value: status for prop, status in {**idle, **running}.items()})
        assert device.status.drying_available and device.status.dust_bag_drying_available
        device._protocol.answer, before = answer, settings_of(device)
        device._protocol.orders.clear()
        if answer == 0:
            await hass.async_add_executor_job(getattr(device, start))
            assert (device.status.drying, device.status.drying_dust_bag) == (start == "start_drying", start != "start_drying")
        else:
            with pytest.raises(DeviceException):
                await hass.async_add_executor_job(getattr(device, start))
            assert settings_of(device) == before
        sent = [order[2][0]["value"] for order in device._protocol.orders]
        assert sent == (orders if answer == 0 else orders[:1])


async def test_mop_of_each_room(hass):
    """Écrite en minuscule, la lettre est comprise ; tout le reste est refusé avant de déranger le robot."""
    async with robot(hass, "r2538a") as device:
        device.capability.auto_change_mop = True
        device._protocol.orders.clear()
        for mops, sent in (({1: "b", "3": "C"}, {"1": 2, "2": 3, "3": 1}), ({1: "mop_a"}, None)):
            call = hass.services.async_call(DOMAIN, "vacuum_set_mop_type", {"entity_id": VACUUM, "mop_type": mops}, blocking=True)
            if sent is None:
                with pytest.raises(vol.Invalid):
                    await call
                assert not device._protocol.orders
            else:
                await call
                [order] = device._protocol.orders
                assert json.loads(order[2][0]["value"]) == {"RoomMopType": sent}
                device._protocol.orders.clear()


async def test_moved_wall_keeps_its_direction(hass):
    """Mur en biais déplacé : sa direction, un nombre à virgule, part telle quelle ; pas donnée, elle reste celle
    du mur. Un autre nombre de murs ou de portes que celui de la carte était ignoré, et l'action réussissait."""
    tilted = [0, 0, 500, 500]
    async with robot(hass, "r2538a") as device:
        device.capability.walls_v3 = False
        for data in (*device._map_manager._saved_map_data.values(), device._map_manager._map_data):
            data.walls = {1: [Wall(*tilted, *tilted, 0, None, 0.7071, -0.7071)]}
        for end, direction in ((600, [0.7071, -0.7071]), (700, [None, None])):
            device._protocol.orders.clear()
            action = {"entity_id": VACUUM, "walls": {1: [[0, 0, end, end, *tilted, 0, *direction]]}, "doors": []}
            await hass.services.async_call(DOMAIN, "vacuum_set_walls", action, blocking=True)
            [order] = device._protocol.orders
            [room] = json.loads(order[2][0]["value"])["wallInfoV2"]["storeys"][0]["r"]
            assert room["w"] == [[0, *tilted, 0.7071, -0.7071, 0, 0, end, end]]
        device._protocol.orders.clear()
        wall = action["walls"][1][0]
        for wrong in ({"walls": {1: [wall, wall]}}, {"walls": {9: [wall]}}, {"doors": [[0] * 11]}):
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(DOMAIN, "vacuum_set_walls", {**action, "map_id": 2, **wrong}, blocking=True)
        assert not device._protocol.orders  # Pas même le choix de l'étage


async def test_every_action_is_tried(hass):
    async with robot(hass, "r2205"):
        registered = set(hass.services.async_services()[DOMAIN])
    assert registered - {action for _, action, _ in ACTIONS} - ELSEWHERE == {"update"}  # Lecture seule


async def test_a_shortcut_keeps_its_name_when_the_new_one_is_refused(hass, caplog):
    """L'amont mettait le raccourci entier à la place de son nom : plus aucune entité ne se mettait à jour."""
    async with robot(hass, "r2205") as device:
        device._protocol.answer = -1
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                DOMAIN, "vacuum_rename_shortcut", {"entity_id": VACUUM, "shortcut_id": 32, "shortcut_name": "Cuisine"}, blocking=True,
            )
        await hass.async_block_till_done()
        assert device.status.shortcuts[32].name == "Salon"
        assert [shortcut["name"] for shortcut in hass.states.get(VACUUM).attributes["shortcuts"].values()] == ["Salon"]
    assert "RecursionError" not in caplog.text


@pytest.mark.parametrize("answer", [-1, None], ids=["refused", "unanswered"])
async def test_the_dock_is_asked_once_to_stay_awake(hass, answer):
    """Son ancienne valeur, 0, redemande l'envoi : remise après un échec, elle tournait sans fin."""
    async with robot(hass, "r2538a") as device:
        assert device.capability.dock_status
        device.data[P.KEEP_ALIVE.value] = 0
        device._protocol.answer = answer
        device._protocol.orders.clear()
        with pytest.raises(DeviceException):
            await hass.async_add_executor_job(device.set_property, P.KEEP_ALIVE, 1)
        assert len(device._protocol.orders) == 1


async def test_a_name_on_the_list_is_accepted_when_another_room_just_took_it(hass):
    """Liste affichée pas encore refaite : le choix en vient, le robot numérote la seconde pièce."""
    async with robot(hass, "p2029") as device:
        study = next(code for code, name in SEGMENT_TYPE_CODE_TO_NAME.items() if name == "Study")
        device._map_manager.editor.set_segment_name(1, study)
        choice = {"entity_id": "select.robot_room_2_name", "option": "Study"}
        assert choice["option"] in hass.states.get(choice["entity_id"]).attributes["options"]
        await hass.services.async_call("select", "select_option", choice, blocking=True)
        assert [device.status.segments[room].name for room in (1, 2)] == ["Study", "Study 2"]
