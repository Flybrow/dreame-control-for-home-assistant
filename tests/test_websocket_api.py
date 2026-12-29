"""Commandes WebSocket générales (control/websocket_api.py) et accès aux appareils chargés
(control/devices.py) : appareil introuvable, liste des appareils, erreur en cours."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import local_map, websocket_api as ws
from custom_components.dreame_control.control.const import DATA_MAP_STREAMS, DATA_STREAMS
from custom_components.dreame_control.control.devices import (
    DeviceNotFound,
    describe_devices,
    floor_changing,
    floor_id,
    floor_key,
    get_coordinator,
    known_device_ids,
    loaded_coordinators,
    may_read,
)
from custom_components.dreame_control.control.settings import async_load_settings
from custom_components.dreame_control.control.websocket_api import history_index
from tests.helpers import serving

MAC = "AA:BB:CC:DD:EE:01"


def _robot(mac: str = MAC):
    """Appareil factice assez complet pour describe_devices et ws_error_info."""
    return SimpleNamespace(
        mac=mac,
        name="Robot",
        info=SimpleNamespace(model="dreame.vacuum.p2028", firmware_version="4.3.9_1234"),
        capability=SimpleNamespace(wifi_map=True, carpet_type=False),
        status=SimpleNamespace(error_image=None),
    )


def _loaded_entry(hass, device, title="D10 Plus", unique_id=None, state=ConfigEntryState.LOADED):
    """Entrée Dreame Control dans l'état `state`, avec son coordinateur."""
    entry = MockConfigEntry(domain=DOMAIN, title=title, unique_id=unique_id or device.mac.lower())
    entry.add_to_hass(hass)
    entry.mock_state(hass, state)
    entry.runtime_data = SimpleNamespace(device=device)
    return entry


# --- Appareils chargés ----------------------------------------------------------


async def test_only_loaded_devices_are_served(hass):
    """Seuls les appareils chargés sont servis : pas une entrée en échec, ni en cours d'arrêt."""
    loaded = _loaded_entry(hass, _robot())
    failed = _loaded_entry(hass, _robot("AA:BB:CC:DD:EE:02"), state=ConfigEntryState.SETUP_RETRY)
    leaving = _loaded_entry(hass, _robot("AA:BB:CC:DD:EE:03"), state=ConfigEntryState.UNLOAD_IN_PROGRESS)

    assert list(loaded_coordinators(hass)) == [loaded.entry_id]
    assert get_coordinator(hass, loaded.entry_id).device.mac == MAC
    for entry_id in (failed.entry_id, leaving.entry_id, "absente"):
        with pytest.raises(DeviceNotFound):
            get_coordinator(hass, entry_id)


async def test_devices_keep_the_configured_order(hass):
    """Le robot démarré le premier ne passe pas devant : une carte sans robot choisi montre le
    premier de la liste, et changerait de robot d'un redémarrage de HA à l'autre."""
    first = _loaded_entry(hass, _robot(), state=ConfigEntryState.SETUP_RETRY)
    second = _loaded_entry(hass, _robot("AA:BB:CC:DD:EE:02"))
    first.mock_state(hass, ConfigEntryState.LOADED)

    assert [d["entry_id"] for d in describe_devices(hass)] == [first.entry_id, second.entry_id]


async def test_devices_command_describes_loaded_devices(hass, hass_ws_client):
    entry = _loaded_entry(hass, _robot())
    er.async_get(hass).async_get_or_create("vacuum", DOMAIN, f"{MAC}_{DOMAIN}", config_entry=entry, suggested_object_id="robot")
    _loaded_entry(hass, _robot("AA:BB:CC:DD:EE:02"), state=ConfigEntryState.NOT_LOADED)
    ws.async_setup_websocket(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/devices"})
    msg = await client.receive_json()
    assert msg["success"], msg
    [device] = msg["result"]
    assert device["entry_id"] == entry.entry_id
    assert device["name"] == "D10 Plus"
    assert device["model"] == "dreame.vacuum.p2028"
    assert device["firmware"] == "4.3.9_1234"
    assert device["entities"] == {"vacuum": {DOMAIN: "vacuum.robot"}}
    assert device["capabilities"]["wifi_map"] is True
    assert device["capabilities"]["carpet_type"] is False
    # Capacité absente de l'appareil : fausse (pas d'erreur).
    assert device["capabilities"]["ai_detection"] is False
    assert len(device["robot_id"]) == 16
    # Seuil d'usure des consommables : valeur d'origine tant que rien n'est réglé.
    assert device["wear_threshold"] == 10
    settings = await async_load_settings(hass, entry.entry_id)
    settings.data["consumable_threshold"] = 25
    await client.send_json({"id": 2, "type": "dreame_control/devices"})
    assert (await client.receive_json())["result"][0]["wear_threshold"] == 25


async def test_former_device_id_of_the_robot_is_listed(hass, hass_ws_client):
    """Appareil partagé avec un routeur, coupé en deux par Home Assistant 2026.8 : les
    automatisations d'alors citent toujours l'ancien identifiant."""
    entry = _loaded_entry(hass, _robot())
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, MAC)})
    [described] = describe_devices(hass)
    assert described["device_ids"] == [device.id]
    former = SimpleNamespace(id=device.id, composite_device_id="avant")
    assert known_device_ids([former, former]) == [device.id, "avant"]


# --- Droits de lecture -------------------------------------------------------------


READ_COMMANDS = [
    {"type": "dreame_control/map/subscribe"},
    {"type": "dreame_control/map/native/subscribe"},
    {"type": "dreame_control/map/history", "index": 1},
    {"type": "dreame_control/error"},
    {"type": "dreame_control/local_map/subscribe"},
]


async def test_a_restricted_user_only_sees_the_robots_he_may_read(hass, hass_ws_client, hass_read_only_user, hass_read_only_access_token):
    """Compte limité à certaines entités (groupe et politique de HA) : un robot dont l'aspirateur
    ne lui est pas ouvert n'existe pas pour lui."""
    registry = er.async_get(hass)
    entries = []
    for number, name in ((1, "ouvert"), (2, "ferme")):
        mac = f"AA:BB:CC:DD:EE:0{number}"
        entry = _loaded_entry(hass, _robot(mac), title=name)
        registry.async_get_or_create("vacuum", DOMAIN, f"{mac}_{DOMAIN}", config_entry=entry, suggested_object_id=name)
        entries.append(entry)
    opened, closed = entries
    ws.async_setup_websocket(hass)
    local_map.register(hass)
    hass_read_only_user.mock_policy({"entities": {"entity_ids": {"vacuum.ouvert": True}}})
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": "dreame_control/devices"})
    msg = await client.receive_json()
    assert [d["entry_id"] for d in msg["result"]] == [opened.entry_id]
    for number, command in enumerate(READ_COMMANDS, 2):
        await client.send_json({"id": number, "entry_id": closed.entry_id, **command})
        msg = await client.receive_json()
        assert msg["error"] == {"code": "not_found", "message": "Unknown device"}, command
    await client.send_json({"id": 20, "type": "dreame_control/error", "entry_id": opened.entry_id})
    assert (await client.receive_json())["result"] == {"image": None}


async def test_a_robot_without_vacuum_entity_needs_full_access(hass, hass_read_only_user):
    entry = _loaded_entry(hass, _robot())
    assert may_read(hass, hass_read_only_user, entry.entry_id)
    hass_read_only_user.mock_policy({"entities": {"entity_ids": {"vacuum.ouvert": True}}})
    assert not may_read(hass, hass_read_only_user, entry.entry_id)


def test_floor_helpers_without_map():
    """Sans carte : pas d'étage (et pas d'erreur)."""
    assert floor_id(None) is None
    assert floor_key(None) is None
    assert floor_key(SimpleNamespace(map_id=17, saved_map_id=None)) == 17
    assert floor_key(SimpleNamespace(map_id=17, saved_map_id=3)) == 3


# --- Appareil introuvable ----------------------------------------------------------


@pytest.mark.parametrize("command", [c for c in READ_COMMANDS if "local_map" not in c["type"]])
async def test_unknown_device_is_reported(hass, hass_ws_client, command):
    """Appareil inconnu ou non chargé : réponse « not_found » immédiate, aucun flux ouvert
    (sinon l'interface attendrait une réponse qui n'arrive jamais)."""
    entry = _loaded_entry(hass, _robot(), state=ConfigEntryState.SETUP_RETRY)
    ws.async_setup_websocket(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "entry_id": entry.entry_id, **command})
    msg = await client.receive_json()
    assert msg["success"] is False
    assert msg["error"] == {"code": "not_found", "message": "Unknown device"}
    assert not hass.data.get(DATA_STREAMS)
    assert not hass.data.get(DATA_MAP_STREAMS)


# --- Erreur en cours ----------------------------------------------------------------


async def test_error_info_gives_the_picture_of_the_solution(hass, hass_ws_client):
    device = _robot()
    ws.async_setup_websocket(hass)
    client = await hass_ws_client(hass)
    with serving(ws, device):
        for number, image in enumerate(("iVBORw0KGgo=", None), 1):
            device.status.error_image = image
            await client.send_json({"id": number, "type": "dreame_control/error", "entry_id": "e"})
            assert (await client.receive_json())["result"] == {"image": image}


def test_two_cleanings_of_the_same_minute_are_told_apart():
    """Nettoyage relancé aussitôt : la carte ouverte est celle de la ligne choisie, pas celle d'à côté."""
    start = datetime(2026, 7, 1, 10, 0, tzinfo=timezone.utc)
    items = [SimpleNamespace(date=start + timedelta(seconds=20)), SimpleNamespace(date=start)]
    device = SimpleNamespace(status=SimpleNamespace(_cleaning_history=items))
    for position, item in enumerate(items, 1):
        assert history_index(device, 1, item.date.timestamp()) == position


@pytest.mark.parametrize(
    ("shown", "several_floors", "changing"),
    [
        ({"saved_map_id": 5}, True, True),
        ({"saved_map_id": 3}, True, False),
        # Robot à un seul étage : il n'y a rien à changer (un nouveau numéro après une cartographie).
        ({"saved_map_id": 5}, False, False),
        # Nouvelle carte en attente de décision : elle n'est d'aucun étage.
        ({"saved_map_id": 5, "temporary_map": True}, True, False),
        ({"saved_map_id": None}, True, False),
        (None, True, False),
    ],
)
def test_floor_changing(shown, several_floors, changing):
    """Étage 3 sélectionné sur le robot : la carte montrée est-elle encore celle d'un autre ?"""
    floors = {3: SimpleNamespace(map_id=3), 5: SimpleNamespace(map_id=5)}
    status = SimpleNamespace(
        current_map=SimpleNamespace(**shown) if shown else None,
        selected_map=floors[3],
        map_data_list=floors,
        multi_map=several_floors,
    )
    assert floor_changing(SimpleNamespace(status=status)) is changing
