"""Listes de choix du robot (code amont patché par la synchro) : vrais choix connus en permanence."""

import copy

import pytest
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from custom_components.dreame_control.const import LOGGER
from custom_components.dreame_control.coordinator import DreameVacuumDataUpdateCoordinator
from custom_components.dreame_control.dreame.types import DreameVacuumProperty as P
from custom_components.dreame_control.select import (
    SEGMENT_SELECTS,
    SELECTS,
    DreameVacuumSegmentSelectEntity,
    DreameVacuumSelectEntity,
)

from .map_robot import MapRobot, floor


class Coordinator(DreameVacuumDataUpdateCoordinator):
    """Vrai coordinateur, sans la connexion au robot."""

    def __init__(self, hass, device):
        self._device = device
        self._available = True
        self._rooms, self._rooms_checked = {}, set()
        DataUpdateCoordinator.__init__(self, hass, LOGGER, name="essai", config_entry=None)


@pytest.fixture
def device(monkeypatch):
    device = MapRobot(monkeypatch, [floor(5)], 5).device
    device.available = True
    device.mac = "AA:BB:CC:DD:EE:FF"
    device.capability.customized_cleaning = True
    device.data[P.SUCTION_LEVEL.value] = 1
    device.status.current_segments[1].suction_level = 1
    return device


def _setting(hass, device, by_room):
    """Puissance d'aspiration : celle du robot, ou celle de la pièce 1."""
    coordinator = Coordinator(hass, device)
    if by_room:
        description = next(d for d in SEGMENT_SELECTS if d.key == P.SUCTION_LEVEL.name.lower())
        entity = DreameVacuumSegmentSelectEntity(coordinator, copy.copy(description), 1)
    else:
        description = next(d for d in SELECTS if d.property_key is P.SUCTION_LEVEL)
        entity = DreameVacuumSelectEntity(coordinator, copy.copy(description))
    entity.hass = hass
    entity.async_write_ha_state = lambda: None
    coordinator.async_add_listener(entity._handle_coordinator_update)
    return entity


@pytest.mark.parametrize("by_room", [False, True], ids=["robot", "pièce"])
def test_choice_is_accepted_as_soon_as_the_setting_is_usable(hass, device, by_room):
    # « Par pièce » décide lequel des deux réglages est utilisable.
    device.data[P.CUSTOMIZED_CLEANING.value] = int(not by_room)
    entity = _setting(hass, device, by_room)
    for _ in range(2):  # à la création, puis après un relevé
        assert not entity.available
        assert "turbo" in entity.options and "unavailable" not in entity.options
        entity.coordinator.async_update_listeners()
    device.data[P.CUSTOMIZED_CLEANING.value] = int(by_room)
    assert entity.available
    entity._valid_option_or_raise("turbo")  # ce que HA vérifie avant d'envoyer le choix
    entity.coordinator.async_update_listeners()
    assert entity.current_option in entity.options


@pytest.mark.parametrize("by_room", [False, True], ids=["robot", "pièce"])
def test_choices_survive_a_disconnected_robot(hass, device, by_room):
    device.data[P.CUSTOMIZED_CLEANING.value] = int(by_room)
    entity = _setting(hass, device, by_room)
    known = list(entity.options)
    device._protocol.connected = False
    entity.coordinator.async_update_listeners()
    assert not entity.available and entity.options == known


def test_room_that_no_longer_exists_has_no_choice(hass, device):
    device.data[P.CUSTOMIZED_CLEANING.value] = 1
    entity = _setting(hass, device, True)
    device.status.current_map.segments = {}
    entity.coordinator.async_update_listeners()
    assert entity.options == ["unavailable"]


def test_unreadable_choices_never_break_an_unavailable_setting(hass, device):
    device.data[P.CUSTOMIZED_CLEANING.value] = 0
    entity = _setting(hass, device, False)

    def broken(_entity):
        raise KeyError("suction")

    entity.entity_description.options = broken
    with pytest.raises(KeyError):
        entity._handle_coordinator_update()
    device._protocol.connected = False
    entity._handle_coordinator_update()
    assert entity.options == ["unavailable"]
