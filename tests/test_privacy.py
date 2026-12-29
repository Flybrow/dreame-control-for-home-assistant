"""Données privées (Wi-Fi, plan du logement, ville, identifiants du compte) : absentes de l'historique,
du journal de débogage et des diagnostics (code amont patché par la synchro)."""

import base64
import json
import logging
import os
import zlib
from queue import Queue
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import requests
from homeassistant.components.recorder.const import SupportedDialect
from homeassistant.components.recorder.db_schema import StateAttributes
from homeassistant.core import Event, State

from custom_components.dreame_control import camera, diagnostics, vacuum
from custom_components.dreame_control.control.local_map import get_local_map
from custom_components.dreame_control.dreame import protocol
from custom_components.dreame_control.dreame.device import DreameVacuumDevice, DreameVacuumDeviceInfo
from custom_components.dreame_control.dreame.map import DreameMapVacuumMapManager, DreameVacuumMapDecoder
from custom_components.dreame_control.dreame.types import (
    Area,
    DreameVacuumProperty as P,
    DreameVacuumPropertyMapping,
    RecoveryMapInfo,
)

from .map_robot import floor, map_frame
from .simulated_robot import simulated, started

FILE = "dreame.vacuum.r2205/COMPTE-123/ROBOT-456/1735300000"
# Adresse de téléchargement : elle donne le plan à qui la lit, tant qu'elle est valable.
SIGNED = f"https://cloud.example/{FILE}?Expires=1&Signature=SIGNATURE-789"
# Refus d'un serveur : le début dit pourquoi, la suite peut porter l'adresse du logement ou celle d'un fichier.
REFUSAL = json.dumps({"code": 500, "msg": "Blocked", "page": f"{' ' * 200}{SIGNED}"})
INFO = {
    "model": "dreame.vacuum.r2205",
    "fw_ver": "4.3.9_1316",
    "mac": "AA:BB:CC:DD:EE:FF",
    "ap": {"ssid": "MaisonDupont", "bssid": "a4:3e:51:00:11:22", "rssi": -52},
    "netif": {"localIp": "192.168.1.23"},
}


def recorded(entity_class, attributes):
    """Attributs que HA écrit dans sa base de données pour une entité de cette classe."""
    unrecorded = entity_class._entity_component_unrecorded_attributes | entity_class._unrecorded_attributes
    state = State("vacuum.robot", "docked", attributes, state_info={"unrecorded_attributes": unrecorded})
    event = Event("state_changed", {"entity_id": "vacuum.robot", "old_state": None, "new_state": state})
    return json.loads(StateAttributes.shared_attrs_bytes_from_event(event, SupportedDialect.SQLITE))


def test_wifi_is_shown_but_neither_located_nor_recorded():
    # L'interface montre le nom du Wi-Fi, le signal et l'adresse IP ; le BSSID situe le logement.
    ap = DreameVacuumDeviceInfo(INFO).ap
    assert ap == {"ssid": "MaisonDupont", "rssi": -52, "ip": "192.168.1.23"}
    assert recorded(vacuum.DreameVacuum, {"ap": ap, "battery": 100}) == {}


def test_home_plan_is_not_recorded():
    attributes = dict.fromkeys(floor(3, zones=[(0, 0, 500, 500)]).as_dict(), "valeur")
    assert {"rooms", "no_go_areas", "charger_position"} <= set(attributes)
    assert recorded(camera.DreameVacuumCameraEntity, attributes) == {}


def test_map_backups_are_shown_without_their_files():
    # Attribut des caméras, lisible par tous : le nom du fichier porte les identifiants du compte.
    shown = RecoveryMapInfo(3, 1735300000, None, f"{FILE}-carte", FILE, 1).as_dict()
    assert set(shown) == {"date", "map_type"}


def test_debug_log_has_no_wifi_nor_plan(caplog):
    caplog.set_level(logging.DEBUG)
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device._ready, device._property_changed = True, MagicMock()
    device._message_callback({"method": "_otc.info", "params": INFO})
    changed = {"siid": 6, "piid": 3, "value": FILE}
    device._message_callback({"method": "properties_changed", "params": [changed]})
    assert device.info.ap["ssid"] == "MaisonDupont"  # message bien traité

    manager = DreameMapVacuumMapManager.__new__(DreameMapVacuumMapManager)
    out = [{"piid": 1, "value": "PLAN-DU-LOGEMENT"}, {"piid": 3, "value": FILE}]
    manager.__dict__.update(
        _protocol=SimpleNamespace(dreame_cloud=False, action=lambda *_: {"code": 0, "out": out}),
        _map_data=None,
        _last_robot_time=0,
        _add_map_data_file=MagicMock(),
    )
    assert manager._request_i_map()
    manager._add_map_data_file.assert_called_once()

    assert "Message Callback" in caplog.text and "Response from device" in caplog.text
    for private in ("MaisonDupont", "a4:3e:51", "192.168.1.23", "PLAN-DU-LOGEMENT", "COMPTE-123"):
        assert private not in caplog.text


@pytest.mark.parametrize(
    ("prop", "value"),
    [
        (P.CURRENT_CITY, '{"city":"Lyon"}'),
        (P.MAP_LIST, json.dumps({"obj_name": FILE})),
        (P.MAP_LIST, FILE),
        (P.RECOVERY_MAP_LIST, FILE),
        (P.SERIAL_NUMBER, "R2205O1234567"),
    ],
)
def test_diagnostics_have_no_place_nor_account(prop, value):
    device = SimpleNamespace(
        data={prop.value: value, P.TIMEZONE.value: "Europe/Paris"},
        _default_properties=list(P),
        auto_switch_data=None,
        ai_data=None,
        status=None,
    )
    assert diagnostics._sanitize(diagnostics._properties(device)) == {"TIMEZONE": "Europe/Paris"}


def b64(text):
    return base64.b64encode(text.encode()).decode()


# Ce qu'un robot dit de son logement, de son compte et de son réseau.
SHORTCUTS = json.dumps([{"id": 32, "name": b64("Chambre de Léa"), "state": "0"}])
PRIVATE_VALUES = {
    P.MAP_LIST: json.dumps({"object_name": FILE}),
    P.RECOVERY_MAP_LIST: json.dumps({"object_name": FILE}),
    P.CURRENT_CITY: "Saint-Malo",
    P.SABBATH_CITY_CODE: "VILLE-35400",
    P.WIFI_INFO: json.dumps({"ssid": "MaisonDupont"}),
    P.SHORTCUTS: SHORTCUTS,
}
PRIVATE = ("COMPTE-123", "SIGNATURE-789", "Saint-Malo", "VILLE-35400", "MaisonDupont", "Léa", b64("Chambre de Léa"))


async def test_diagnostics_have_no_plan_nor_names(hass):
    """Fichier téléchargé depuis HA pour un rapport public : les cartes y sont en chiffres. L'amont y mettait
    les cartes entières, compressées, avec le nom des pièces ; ceux-ci étaient aussi en clair à côté."""
    with simulated(hass, floors=2, rooms=3, obstacles=2) as robots:
        entry = await started(hass)
        robot = robots[0]
        robot.data.update({prop.value: value for prop, value in PRIVATE_VALUES.items()})
        await hass.async_add_executor_job(robot.reload_shortcuts)
        robot._map_manager._saved_map_data[1].no_go_areas = [Area(1234, 200, 600, 200, 600, 700, 1234, 700)]
        # Zone nommée : son nom est dans l'identifiant de son bouton.
        zone = {"id": "a1b2c3", "name": "Lit de Léa", "show_name": True, "x": 0, "y": 0, "width": 900, "height": 900, "angle": 0}
        await get_local_map(hass, entry.entry_id).async_set_zones(1, [zone])
        await hass.async_block_till_done()
        assert hass.states.get("button.robot_clean_lit_de_lea")
        report = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
        assert robot.status.shortcuts, "raccourci non lu : le test est à revoir"
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
    text = json.dumps(report, ensure_ascii=False)
    for private in (*PRIVATE, "lit_de_lea", "Pièce 1", b64("Pièce 1"), "Étage 1", "1234, 200", "127.0.0.1", "AA:BB:CC:DD:EE:01"):
        assert private not in text, private
    # De quoi comprendre un problème de carte, sans le plan.
    floors = report["maps"]["saved"]
    assert list(floors) == ["1", "2"] and report["maps"]["current"]["counts"]["obstacles"] == 2
    assert floors["1"]["size"] == [100, 100, 50] and floors["1"]["version"] == 1
    assert floors["1"]["counts"]["segments"] == 3 and floors["1"]["counts"]["no_go_areas"] == 1
    assert report["properties"]["BATTERY_LEVEL"] == 100 and report["entities"]["vacuum"]["battery"] == 100
    assert report["device"]["serial_number"] == "R0000"  # le début, qui donne le modèle ; la suite est masquée


@pytest.mark.parametrize("code", [0, -1], ids=["modifications acceptées", "modifications refusées"])
async def test_debug_log_of_a_robot_tells_nothing_of_its_home(hass, caplog, code):
    """Intégration entière en débogage : le robot annonce ses fichiers, sa ville et ses raccourcis, puis chaque
    téléchargement échoue (avertissement, écrit même sans débogage)."""
    with simulated(hass, floors=1) as robots:
        entry = await started(hass)
        robot, maps = robots[0], robots[0]._map_manager
        cloud = robot._protocol.cloud
        cloud.get_interim_file_url = cloud.get_file_url = lambda _name: SIGNED
        cloud.get_file = lambda _url: None
        answer = {"code": code, "out": []}
        robot._protocol.action = lambda *_a, **_k: answer
        robot._protocol.action_async = lambda callback, *_a, **_k: protocol._run_callback(callback, answer)
        obstacle = next(iter(maps._map_data.obstacles.values()))
        obstacle.file_name, obstacle.key = FILE, "clé"
        maps._saved_map_data[1].recovery_map_list = [RecoveryMapInfo(1, 1735300000, None, FILE, FILE, 1)]
        caplog.set_level(logging.DEBUG)
        caplog.clear()

        def session():
            mapping = DreameVacuumPropertyMapping
            robot._message_callback(
                {"method": "properties_changed", "params": [{**mapping[p], "value": v} for p, v in PRIVATE_VALUES.items()]}
            )
            maps.request_map_list()
            maps.request_recovery_map_list()
            maps._add_cloud_map_data(None, FILE, None)
            maps.get_history_map(FILE)
            maps.get_recovery_map_file(1, 1)
            maps.get_obstacle_image(maps._map_data, 0)
            robot.update_map_data_async({"nsr": {"1": {"name": b64("Chambre de Léa")}}})
            robot.call_shortcut_action("EDIT_COMMAND", {"id": 32, "name": b64("Chambre de Léa")})

        await hass.async_add_executor_job(session)
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
    sent = "Send action failed" if code else "Send action"
    steps = ("CURRENT_CITY", "MAP_LIST Changed", "Get Recovery Map List", "Request map data from cloud failed")
    for said in (*steps, f"{sent} SHORTCUTS", f"{sent} UPDATE_MAP_DATA async"):
        assert said in caplog.text, f"{said} : étape non passée, le test est à revoir"
    for private in PRIVATE:
        assert private not in caplog.text, private


@pytest.mark.parametrize("account", ["DreameVacuumDreameHomeCloudProtocol", "DreameVacuumMiHomeCloudProtocol"])
def test_failed_download_does_not_give_the_address(caplog, account):
    """L'erreur réseau contient elle aussi l'adresse signée (« … with url: /fichier?Signature=… »)."""
    cloud = object.__new__(getattr(protocol, account))
    cloud._strings = list(protocol.DREAME_STRINGS)
    unreachable = MagicMock(side_effect=ConnectionError(f"Max retries exceeded with url: {SIGNED}"))
    with patch.object(cloud, "_http", unreachable, create=True), patch.object(cloud, "_get_session", create=True) as session:
        session.return_value.get = unreachable
        assert cloud.get_file(SIGNED, 1) is None
    assert unreachable.call_count == 2 and "ConnectionError" in caplog.text
    assert "SIGNATURE-789" not in caplog.text and "COMPTE-123" not in caplog.text


def _xiaomi(*answers):
    """Compte Xiaomi dont les serveurs donnent ces réponses, puis ne répondent plus. L'erreur de `requests` cite
    alors l'adresse entière, après les redirections : elle porte de quoi ouvrir la session."""
    client = protocol.DreameVacuumMiHomeCloudProtocol("compte@exemple.fr", "SECRET", "de", None, "ROBOT-456")
    answers = list(answers)

    def ask(url, **_kwargs):
        if answers:
            return answers.pop(0)
        raise requests.ConnectionError(f"HTTPSConnectionPool: Max retries exceeded with url: {url} -> {SIGNED}")

    client._session_obj = SimpleNamespace(
        get=ask, post=ask, close=lambda: None, cookies=[SimpleNamespace(name="identity_session", value="s", domain="")]
    )
    client._location = SIGNED
    client._ssecurity = base64.b64encode(b"0123456789abcdef").decode()
    client._connected = True
    client.verification_url = f"https://account.xiaomi.com/fe/service/identity/authStart?context={FILE}"
    return client


def _page(text="{}", url="", status=200):
    return SimpleNamespace(status_code=status, text=text, url=url, headers={}, cookies=[])


IDENTITY = _page('{"options": [4]}')
VERIFIED = _page(json.dumps({"code": 0, "location": SIGNED}))
PHONE = _page(url="https://account.xiaomi.com/fe/service/verifyPhone?skipUrl=/fe/suite?Signature=SIGNATURE-789")
XIAOMI_FAILURES = {
    "Login step 1 failed": (lambda client: client.login_step_1(), ()),
    "Login step 2 failed": (lambda client: client.login_step_2(), ()),
    "Login step 3 failed": (lambda client: client.login_step_3(), ()),
    "Failed to send 2FA code": (lambda client: client.send_2fa_code(), ()),
    "2FA Exception": (lambda client: client.verify_code("123456"), (IDENTITY, VERIFIED)),
    "Could not follow phone confirmation": (lambda client: client.verify_code("123456"), (IDENTITY, VERIFIED, PHONE)),
    "Could not parse identity/list": (lambda client: client.verify_code("123456"), (_page(f"<a href='{SIGNED}'>"),)),
    "Error while executing request": (lambda client: client.send("get_properties", [], 0), ()),
    '"msg": "Blocked"': (lambda client: client.request(f"{client.get_api_url()}/home/rpc", {}, 0), (_page(REFUSAL, status=500),)),
}


@pytest.mark.parametrize("said", XIAOMI_FAILURES)
def test_failed_xiaomi_request_does_not_give_the_address(caplog, said):
    """Connexion, vérification en deux étapes, puis chaque demande au robot : la nature de l'erreur suffit."""
    caplog.set_level(logging.DEBUG)
    ask, answers = XIAOMI_FAILURES[said]
    assert not ask(_xiaomi(*answers))
    assert said in caplog.text, "étape non passée : le test est à revoir"
    for private in ("SIGNATURE-789", "COMPTE-123", "ROBOT-456", "compte@exemple.fr", "SECRET"):
        assert private not in caplog.text, private


DREAME_REFUSALS = {
    "Login failed: ": (403, lambda cloud: cloud.login()),
    "Login failed (503): ": (503, lambda cloud: cloud.login()),
    "Get device file failed: Session invalid ": (401, lambda cloud: cloud.get_device_file(FILE, 1)),
    "Get device file failed! ": (500, lambda cloud: cloud.get_device_file(FILE, 1)),
    "Execute api call failed: Session invalid ": (401, lambda cloud: cloud.request("https://cloud.example", "{}", 0)),
    "Execute api call failed with response: ": (500, lambda cloud: cloud.request("https://cloud.example", "{}", 0)),
}


@pytest.mark.parametrize("said", DREAME_REFUSALS)
def test_only_the_beginning_of_a_refusal_is_written_to_the_log(caplog, said):
    """Compte Dreame : l'amont écrivait toute la réponse du serveur."""
    status, ask = DREAME_REFUSALS[said]
    cloud = protocol.DreameVacuumDreameHomeCloudProtocol("compte@exemple.fr", "SECRET", "dreame", "de", None, "ROBOT-456")
    with patch.object(cloud, "_http", return_value=(200, b"{}")):
        cloud.login()  # prépare les en-têtes des demandes
    with patch.object(cloud, "_http", return_value=(status, REFUSAL.encode())):
        assert not ask(cloud)
    assert said in caplog.text and '"msg": "Blocked"' in caplog.text
    for private in ("SIGNATURE-789", "COMPTE-123", "ROBOT-456", "compte@exemple.fr", "SECRET"):
        assert private not in caplog.text, private


@pytest.mark.parametrize("account", ["DreameVacuumDreameHomeCloudProtocol", "DreameVacuumMiHomeCloudProtocol"])
def test_failed_request_in_the_background_does_not_give_the_address(caplog, account):
    cloud = object.__new__(getattr(protocol, account))
    cloud._queue, answers = Queue(), []
    cloud._queue.put((answers.append, "url", None, 0))
    cloud._queue.put(())  # fin de la file
    with patch.object(cloud, "_api_call", side_effect=ValueError(f"Invalid answer from {SIGNED}")):
        cloud._api_task()
    assert answers == [None] and "ValueError" in caplog.text
    assert "SIGNATURE-789" not in caplog.text and "COMPTE-123" not in caplog.text


@pytest.mark.parametrize("ask", ["get_file_url", "get_interim_file_url"])
def test_address_of_a_file_is_not_written_to_the_log(caplog, ask):
    caplog.set_level(logging.DEBUG)
    client = _xiaomi()
    with patch.object(client, "_api_call", lambda *_a, **_k: {"code": 0, "result": {"url": SIGNED}}):
        assert getattr(client, ask)(FILE) == SIGNED
    assert "file url result: 0" in caplog.text
    assert "SIGNATURE-789" not in caplog.text and "COMPTE-123" not in caplog.text


@pytest.mark.parametrize("ask", ["action", "action_async"])
def test_contents_of_an_action_are_not_written_to_the_log(caplog, ask):
    """Édition de la carte : elle porte le nom des pièces et la place des zones."""
    caplog.set_level(logging.DEBUG)
    transport = protocol.DreameVacuumProtocol("192.0.2.7", "0" * 32)
    parameters = [{"piid": 4, "value": b64("Chambre de Léa")}]
    with patch.object(transport, "send") as sent, patch.object(transport, "send_async", sent):
        getattr(transport, ask)(*([None] if ask == "action_async" else []), 6, 2, parameters)
    assert sent.call_args.kwargs["parameters"]["in"] == parameters
    assert "Send Action" in caplog.text and b64("Chambre de Léa") not in caplog.text


def test_refused_device_details_are_not_written_to_the_log(caplog):
    """Compte Dreame : réponse incomplète du serveur. Elle décrit le robot (adresse, Wi-Fi) ou répète la demande."""
    caplog.set_level(logging.DEBUG)
    cloud = protocol.DreameVacuumDreameHomeCloudProtocol("u", "p", "dreame", "de", None, "ROBOT-456")
    cloud._strings = list(protocol.DREAME_STRINGS)
    details = {"code": 0, "msg": "ok", "data": {"localip": "192.168.1.23", "ssid": "MaisonDupont"}}
    with patch.object(cloud, "_api_call", lambda *_a, **_k: details):
        with patch.object(cloud, "get_devices", lambda: None), patch.object(cloud, "_handle_device_info"):
            assert cloud.get_device_info() is None
        assert cloud.send("get_properties", [], 0) is None
    for said in ("Get Device OTC Info Retrying", "Failed to execute api call"):
        assert said in caplog.text, said
    assert "MaisonDupont" not in caplog.text and "192.168.1.23" not in caplog.text


def test_debug_log_names_the_contents_of_a_map_only(caplog):
    caplog.set_level(logging.DEBUG)
    room = b64("Chambre de Léa")
    data = {
        "timestamp_ms": 1735300000000,
        "seg_inf": {"1": {"nei_id": [], "type": 0, "index": 0, "name": room}},
        "vw": {"rect": [[111, 222, 333, 444]], "line": [], "mop": []},
        "ai_obstacle": [[1.0, 2.0, 128, 0.9, "clé", "PHOTO-DU-SALON.jpg"]],
        "funiture_info": [],
    }
    decoded, _saved = DreameVacuumMapDecoder.decode_map(map_frame(data))
    assert decoded.map_id == 3 and "seg_inf" in caplog.text
    for private in (room, "111, 222", "PHOTO-DU-SALON"):
        assert private not in caplog.text


def test_unreadable_map_is_not_written_to_the_log(caplog):
    # Avant : la carte entière (plan du logement, noms des pièces), et sa clé si elle est chiffrée.
    plan = base64.b64encode(zlib.compress(b"\0" * 27 + os.urandom(2000) + b'{"name": "Chambre"}')[:-40]).decode()
    assert DreameVacuumMapDecoder.decode_map_partial(plan) is None
    assert DreameVacuumMapDecoder.decode_map_partial(f"{plan},cle-de-la-carte") is None
    assert "failed" in caplog.text
    assert plan[:40] not in caplog.text and "cle-de-la-carte" not in caplog.text
    assert "Tasshack" not in caplog.text  # les rapports d'erreur vont au projet installé
