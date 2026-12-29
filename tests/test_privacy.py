"""Données privées (Wi-Fi, plan du logement, ville, identifiants du compte) : absentes de l'historique,
du journal de débogage et des diagnostics (code amont patché par la synchro)."""

import json
import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from homeassistant.components.recorder.const import SupportedDialect
from homeassistant.components.recorder.db_schema import StateAttributes
from homeassistant.core import Event, State

from custom_components.dreame_control import camera, diagnostics, vacuum
from custom_components.dreame_control.dreame.device import DreameVacuumDevice, DreameVacuumDeviceInfo
from custom_components.dreame_control.dreame.map import DreameMapVacuumMapManager
from custom_components.dreame_control.dreame.types import DreameVacuumProperty as P, RecoveryMapInfo

from .map_robot import floor

FILE = "dreame.vacuum.r2205/COMPTE-123/ROBOT-456/1735300000"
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
