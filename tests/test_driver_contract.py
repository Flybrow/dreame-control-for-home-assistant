"""Contrat avec le pilote amont (généré par la synchro) : tout ce que nous lui demandons existe.

Les autres tests remplacent le robot par un faux : une méthode, un état ou un paramètre renommé (ou
déplacé) par une nouvelle version de l'amont y passerait inaperçu. Ici, les vraies classes du pilote
et les vrais schémas de ses actions."""

import inspect
import re
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dreame_control import vacuum
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control.editor_api import MAP_OBJECTS, ROOM_SETTINGS
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import MapData

from .test_contract import INTEGRATION, _frontend_text

# Méthodes du robot appelées par control/ : paramètres transmis, dans l'ordre.
SENT = {
    "_request_properties": ["properties"],
    "backup_map": ["map_id"],
    "delete_map": ["map_id"],
    "delete_scheduled_task": ["schedule_id"],
    "discard_temporary_map": [],
    "get_map": ["map_index"],
    "get_map_for_render": ["map_data"],
    "get_property": ["prop"],
    "history_map": ["index"],
    "merge_segments": ["map_id", "segments"],
    "recovery_map": ["map_id", "index"],
    "rename_map": ["map_id", "map_name", "cb"],
    "restore_map": ["recovery_map_index", "map_id"],
    "save_temporary_map": [],
    "set_carpet_area": ["carpets", "deleted_carpets"],
    "set_carpet_type": ["id", "object_type", "type"],
    "set_cleaning_sequence": ["cleaning_sequence"],
    "set_curtain": ["curtains"],
    "set_custom_carpet_cleaning": ["id", "object_type", "carpet_cleaning"],
    "set_floor_material": ["material", "map_id"],
    "set_furniture": ["furnitures"],
    "set_hidden_segments": ["hidden_segments", "map_id"],
    "set_property": ["prop", "value"],
    "set_restricted_zone": ["walls", "zones", "no_mops", "cb"],
    "set_segment_name": ["segment_id", "segment_type", "custom_name", "cb"],
    "set_selected_map": ["map_id"],
    "set_virtual_threshold": ["virtual_thresholds"],
    "split_segments": ["map_id", "segment", "line"],
    "start_fast_mapping": [],
    "update_map": [],
}
# Lus sur l'appareil du registre de HA (même nom de variable), pas sur le robot.
HA_DEVICE = {"id", "labels", "area_id", "name_by_user"}


def _control_text() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in (INTEGRATION / "control").glob("*.py"))


@pytest.fixture(name="device")
def device_fixture():
    return DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)


@pytest.mark.parametrize("method", SENT)
def test_robot_methods_take_what_we_send(method):
    """Mêmes noms, même ordre (la plupart sont transmis sans nom) ; le reste est facultatif."""
    parameters = list(inspect.signature(getattr(DreameVacuumDevice, method)).parameters.values())[1:]
    sent = SENT[method]
    assert [p.name for p in parameters[: len(sent)]] == sent
    assert [p.name for p in parameters[len(sent) :] if p.default is inspect.Parameter.empty] == []


def test_everything_we_read_on_the_robot_exists(device):
    text = _control_text()
    used = set(re.findall(r"\bdevice\.([a-z_]+)", text)) - HA_DEVICE
    used |= {method for method, *_ in ROOM_SETTINGS.values()} | {method for _key, method, _label in MAP_OBJECTS}
    assert sorted(used - set(dir(device))) == []
    # Méthode appelée depuis peu : ses paramètres sont à noter dans SENT.
    assert {name for name in used if inspect.isfunction(getattr(DreameVacuumDevice, name, None))} == set(SENT)
    status = set(re.findall(r"\bstatus\.([a-z_]+)", text)) | {"_cleaning_history"}
    assert len(status) > 10 and sorted(status - set(dir(device.status))) == []
    capability = set(re.findall(r"\bcapability\.([a-z_]+)", text))
    assert capability and sorted(capability - set(dir(device.capability))) == []


# Attributs de l'aspirateur lus par control/ et par l'interface (étage, départs, passages, cartes).
ATTRIBUTES = {
    "cleaned_area",
    "cleaning_time",
    "has_saved_map",
    "has_temporary_map",
    "maps",
    "rooms",
    "schedule",
    "selected_map",
    "selected_map_id",
    "started",
    "timezone",
}


def test_vacuum_attributes_we_read_are_still_given(device):
    """Renommé par l'amont : sans étage connu, l'interface ne compare plus rien ; sans « started »,
    plus de confirmation avant de remplacer une tâche ni de suivi des passages."""
    device.info = SimpleNamespace(version="4.3.9_1234", ap=None)  # lu à la connexion
    floor = MapData()
    floor.map_id, floor.map_index, floor.segments = 3, 1, {}
    values = {"CLEANING_TIME": 3, "CLEANED_AREA": 4, "TIMEZONE": "Europe/Paris", "SCHEDULE": ""}
    with patch.multiple(
        type(device.status),
        map_list=[3],
        map_data_list={3: floor},
        selected_map=floor,
        current_map=None,
        _get_property=lambda _self, prop: values.get(prop.name),
    ):
        assert sorted(ATTRIBUTES - set(device.status.attributes)) == []


# Actions du pilote envoyées par l'interface (paramètres vérifiés de leur côté par ses propres tests).
CALL = re.compile(r'(?:callDreame\([^"]*|_shortcutCall\(|\baction: )"(?:dreame_control\.)?(vacuum_[a-z_]+)"')
ACTIONS = {
    "vacuum_clean_segment": {"segments": [2, 1], "repeats": 2},
    "vacuum_clean_spot": {"points": [[1200, -300]], "repeats": 1},
    "vacuum_clean_zone": {"zone": [[0, 0, 1500, 1500]], "repeats": 2},
    "vacuum_delete_shortcut": {"shortcut_id": 32},
    "vacuum_goto": {"x": 1200, "y": -300},
    "vacuum_remote_control_move_step": {"velocity": 100, "rotation": -40},
    "vacuum_rename_shortcut": {"shortcut_id": 32, "shortcut_name": "Matin"},
    "vacuum_set_obstacle_ignore": {"x": 1200, "y": -300, "obstacle_ignored": True},
    "vacuum_set_router_position": {"x": 1200, "y": -300},
}


async def test_actions_accept_what_the_interface_sends(hass):
    used = set(CALL.findall(_frontend_text())) - {"vacuum_clean_named_zone"}  # la nôtre
    assert used == set(ACTIONS)
    schemas = {}
    platform = Mock()
    platform.async_register_entity_service = lambda name, schema, func, **_kw: schemas.update({name: (schema, func)})
    entry = MockConfigEntry(domain=DOMAIN)
    hass.data[DOMAIN] = {entry.entry_id: SimpleNamespace()}
    token = entity_platform.current_platform.set(platform)
    try:
        with patch.object(vacuum.DreameVacuum, "__init__", lambda *_args: None):
            await vacuum.async_setup_entry(hass, entry, lambda _entities: None)
    finally:
        entity_platform.current_platform.reset(token)
    for name, data in ACTIONS.items():
        schema, method = schemas[name]
        assert cv.make_entity_service_schema(schema)({"entity_id": "vacuum.robot", **data})
        # Action ouverte à tous : enregistrée par le nom de sa méthode, qui prend ces paramètres.
        if isinstance(method, str):
            inspect.signature(getattr(vacuum.DreameVacuum, method)).bind(None, **data)
