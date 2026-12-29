"""Réglages du robot (code amont patché par la synchro) : pièces partagées, bornes de chaque robot."""

from types import SimpleNamespace
from unittest.mock import patch

from custom_components.dreame_control.dreame.types import Segment
from custom_components.dreame_control.number import NUMBERS, DreameVacuumNumberEntity

from .simulated_robot import simulated, started

MODEL, ROOMS = "r2449k", 6


def _room_entities(hass):
    return [state for state in hass.states.async_all() if "_room_" in state.entity_id]


async def test_rooms_are_compared_once_for_all_the_entities(hass):
    """Avant : chaque entité comparait sa propre copie de toutes les pièces, à chaque message reçu."""
    with simulated(hass, model=MODEL, floors=2, rooms=ROOMS):
        coordinator = (await started(hass)).runtime_data
        assert len(_room_entities(hass)) > 5 * ROOMS
        compared, equal = [], Segment.__eq__
        with patch.object(Segment, "__eq__", lambda a, b: compared.append(a) or equal(a, b)):
            coordinator.async_set_updated_data()
        assert 0 < len(compared) <= 2 * ROOMS  # carte affichée, carte choisie


async def test_changed_room_setting_reaches_its_entity_only(hass):
    with simulated(hass, model=MODEL, floors=2, rooms=ROOMS) as robots:
        coordinator = (await started(hass)).runtime_data
        before = {state.entity_id: state.state for state in _room_entities(hass)}
        maps = robots[0]._map_manager
        for data in (maps._map_data, maps._saved_map_data[1]):
            data.segments[2].cleaning_times = 3
        coordinator.async_set_updated_data()
        after = {state.entity_id: state.state for state in _room_entities(hass)}
        changed = {entity_id for entity_id in before if before[entity_id] != after[entity_id]}
        assert changed == {"select.robot_room_2_cleaning_times"}, changed
        # Rien n'a changé depuis : les entités gardent la même copie.
        rooms = coordinator.rooms(True)
        coordinator.async_set_updated_data()
        assert coordinator.rooms(True) is rooms


def _number(hass, maximum):
    status = SimpleNamespace(
        self_clean_area_min=5, self_clean_area_max=maximum, self_clean_value=0, self_clean_area_default=5,
        current_map=None, has_saved_map=False,
    )
    device = SimpleNamespace(status=status, name="Robot", mac="aa", device_connected=True, capability=SimpleNamespace())
    description = next(d for d in NUMBERS if d.key == "self_clean_area")
    entity = DreameVacuumNumberEntity(SimpleNamespace(device=device, hass=hass), description)
    entity.async_write_ha_state = lambda: None
    return entity


async def test_limits_belong_to_each_robot(hass):
    """L'amont les écrivait dans la description, commune à tous les robots ; HA gardait les premières lues."""
    small, large = _number(hass, 10), _number(hass, 35)
    assert (small.native_max_value, large.native_max_value) == (10, 35)
    small.device.status.self_clean_area_max = 15
    small._handle_coordinator_update()
    assert (small.native_max_value, large.native_max_value) == (15, 35)
