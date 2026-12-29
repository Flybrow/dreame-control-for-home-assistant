"""Action `vacuum.clean_area` de HA : pièces du robot associées à celles de la maison."""

from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest
from homeassistant.components.vacuum import StateVacuumEntity
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .simulated_robot import floor, simulated, started

# Une pièce de la maison sur deux étages : « couloir ».
AREAS = {"cuisine": ["1_1"], "salon": ["1_2", "1_3"], "chambre": ["2_1"], "couloir": ["1_3", "2_2"]}


def _seen(*floors):
    """Pièces du robot, comme HA les a notées le jour de l'association (trois par étage)."""
    return [{"id": f"{f}_{r}", "name": f"Pièce {r}", "group": f"Map {f}"} for f in floors for r in (1, 2, 3)]


@asynccontextmanager
async def _associated(hass, *, floors=2):
    """Robot chargé, ses pièces associées à celles de la maison ; rend son coordinateur et son pilote."""
    hass.config.language = "fr"
    with simulated(hass, floors=floors) as robots:
        entry = await started(hass)
        options = {"area_mapping": AREAS, "last_seen_segments": _seen(*range(1, floors + 1))}
        er.async_get(hass).async_update_entity_options("vacuum.robot", "vacuum", options)
        yield entry.runtime_data, robots[0]
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


def _said_to_have_changed(hass, coordinator):
    """Réparation de HA « les pièces ont changé », après un relevé ?"""
    coordinator.async_update_listeners()
    entity = er.async_get(hass).async_get("vacuum.robot")
    return ir.async_get(hass).async_get_issue("vacuum", f"segments_changed_{entity.id}") is not None


def _receive(maps, floors):
    """Étages enregistrés, rangés comme le pilote les range."""
    maps._saved_map_data = floors
    maps._refresh_map_list()


async def test_rooms_not_received_yet_are_not_a_change(hass):
    """Démarrage de HA : les cartes arrivent après les réglages, l'étage courant avant les autres. HA
    demandait d'associer de nouveau les pièces, et la demande restait jusqu'au redémarrage suivant."""
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        maps._map_list_object_name = "ali/liste"
        saved = maps._saved_map_data
        _receive(maps, {})
        assert not _said_to_have_changed(hass, coordinator)
        _receive(maps, {1: saved[1]})
        assert not _said_to_have_changed(hass, coordinator)
        _receive(maps, saved)
        maps._need_map_list_request, maps._saved_maps_complete = False, True
        assert not _said_to_have_changed(hass, coordinator)
        # Vrai changement : une pièce de moins.
        _receive(maps, {1: floor(1, 2), 2: saved[2]})
        assert _said_to_have_changed(hass, coordinator)


async def test_rooms_that_came_back_end_the_repair(hass, monkeypatch):
    """Pièces de nouveau celles de l'association (carte restaurée) : rien n'est plus à réparer. HA sait retirer sa
    demande depuis la 2027.1 ; avant, elle reste jusqu'au redémarrage."""

    def delete(entity):
        ir.async_delete_issue(entity.hass, "vacuum", f"segments_changed_{entity.registry_entry.id}")

    if not hasattr(StateVacuumEntity, "async_delete_segments_issue"):
        monkeypatch.setattr(StateVacuumEntity, "async_delete_segments_issue", delete, raising=False)
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        saved = maps._saved_map_data
        _receive(maps, {1: floor(1, 2), 2: saved[2]})
        assert _said_to_have_changed(hass, coordinator)
        _receive(maps, {})
        assert _said_to_have_changed(hass, coordinator), "cartes pas encore lues : rien ne dit que c'est réparé"
        _receive(maps, saved)
        assert not _said_to_have_changed(hass, coordinator)


async def test_new_map_waiting_for_a_decision_is_not_a_change(hass):
    """Un seul étage, nouvelle carte à garder ou à jeter : les pièces enregistrées sont les mêmes."""
    async with _associated(hass, floors=1) as (coordinator, robot):
        with patch.object(type(robot.status), "multi_map", False):
            assert not _said_to_have_changed(hass, coordinator)
            robot._map_manager._map_data.temporary_map = True
            assert not _said_to_have_changed(hass, coordinator)


async def _clean(hass, *areas):
    await hass.services.async_call(
        "vacuum", "clean_area", {"entity_id": "vacuum.robot", "cleaning_area_id": list(areas)}, blocking=True
    )


async def test_only_the_rooms_of_this_floor_are_cleaned(hass):
    """Pièces de la maison sur deux étages : celles de l'étage du robot sont nettoyées. Aucune ne l'est :
    une erreur le dit (l'action réussissait, sans que le robot bouge)."""
    async with _associated(hass) as (_coordinator, robot):
        with patch.object(robot, "clean_segment") as clean:
            await _clean(hass, "cuisine", "chambre", "couloir")
            assert clean.call_args.args[0] == [1, 3]
            clean.reset_mock()
            with pytest.raises(ServiceValidationError, match="sur un autre étage") as error:
                await _clean(hass, "chambre")
            assert error.value.translation_key == "rooms_other_floor"
            robot._map_manager._map_data = None  # carte pas encore reçue
            with pytest.raises(ServiceValidationError, match="n'est pas connu") as error:
                await _clean(hass, "cuisine")
            assert error.value.translation_key == "rooms_floor_unknown"
            assert not clean.called
