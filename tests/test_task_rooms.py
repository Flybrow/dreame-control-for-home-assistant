"""Pièces terminées du nettoyage en cours : suivies par l'intégration d'après l'aspirateur seul,
sans page ouverte, pour qu'une page rouverte (ou laissée cachée) les retrouve toutes."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import task_rooms
from custom_components.dreame_control.control.map_stream import MapStream
from custom_components.dreame_control.control.task_passes import DATA_TASKS, TaskPasses
from custom_components.dreame_control.control.task_rooms import MIN_STAY, TaskRooms

VACUUM = "vacuum.robot"
LIVING, KITCHEN, BEDROOM = 1, 2, 3
LONG = 10 * MIN_STAY


def _follow(*steps, first=None):
    """Rejoue des étapes (secondes passées ainsi, état, pièce sous le robot, autres attributs)."""
    now = [1000.0]
    rooms = TaskRooms(first or {})
    with patch.object(task_rooms.time, "monotonic", lambda: now[0]):
        for seconds, state, room, *extra in steps:
            attributes = {"current_segment": room, **(extra[0] if extra else {})}
            rooms.observe(state, attributes)
            now[0] += seconds
            # Le robot continue (batterie, surface…) : l'entité change plusieurs fois par étape.
            rooms.observe(state, attributes)
    return rooms.done


def test_room_left_for_another_after_a_minute_is_finished():
    assert _follow((LONG, "cleaning", LIVING), (LONG, "cleaning", KITCHEN), (0, "cleaning", BEDROOM)) == {LIVING, KITCHEN}
    # Pièce en cours : pas encore finie, même après longtemps.
    assert _follow((LONG, "cleaning", LIVING)) == set()


def test_room_only_crossed_is_not_finished():
    assert _follow((MIN_STAY - 1, "cleaning", LIVING), (LONG, "cleaning", KITCHEN), (0, "cleaning", BEDROOM)) == {KITCHEN}


def test_no_room_under_the_robot_does_not_end_the_stay():
    # Seuil de porte, bord de carte (0), ou attribut absent : toujours dans la même pièce.
    steps = [(40, "cleaning", LIVING), (5, "cleaning", 0), (5, "cleaning", None), (40, "cleaning", LIVING)]
    assert _follow(*steps, (0, "cleaning", KITCHEN)) == {LIVING}


def test_room_left_to_recharge_is_finished_only_if_the_robot_cleans_elsewhere_afterwards():
    away = [(LONG, "cleaning", LIVING), (LONG, "cleaning", KITCHEN), (40, "returning", LIVING), (5400, "docked", LIVING)]
    # Reparti, il traverse le séjour (base) : rien n'est encore décidé pour la cuisine.
    back = [*away, (20, "cleaning", LIVING)]
    assert _follow(*back) == {LIVING}
    # Il revient la finir : terminée quand il la quitte.
    assert _follow(*back, (LONG, "cleaning", KITCHEN)) == {LIVING}
    assert _follow(*back, (LONG, "cleaning", KITCHEN), (0, "cleaning", BEDROOM)) == {LIVING, KITCHEN}
    # Il nettoie la suivante : la cuisine était finie.
    assert _follow(*back, (MIN_STAY, "cleaning", BEDROOM)) == {LIVING, KITCHEN}


def test_mop_washed_between_the_rooms():
    # À la station, Home Assistant dit « nettoyage » pendant le lavage : l'attribut « docked » le distingue.
    wash = [(30, "returning", LIVING), (120, "cleaning", LIVING, {"docked": True})]
    steps = [(LONG, "cleaning", KITCHEN), *wash, (LONG, "cleaning", BEDROOM), *wash, (LONG, "cleaning", LIVING)]
    assert _follow(*steps) == {KITCHEN, BEDROOM}


@pytest.mark.parametrize("state", ["paused", "error", "idle"])
def test_robot_stopped_on_the_way_has_not_left_its_room(state):
    # Soulevé puis reposé ailleurs un instant : la pièce en cours reste la même.
    steps = [(LONG, "cleaning", KITCHEN), (300, state, BEDROOM), (30, "cleaning", KITCHEN)]
    assert _follow(*steps) == set()
    assert _follow(*steps, (0, "cleaning", BEDROOM)) == {KITCHEN}


def test_rooms_reported_by_the_robot_are_kept():
    # Une mise à jour partielle de la carte peut ne plus les contenir.
    steps = [(10, "cleaning", KITCHEN, {"completed_segments": [LIVING]}), (10, "cleaning", KITCHEN, {"completed_segments": None})]
    assert _follow(*steps) == {LIVING}


def test_rooms_reported_for_the_previous_cleaning_are_ignored():
    # Au départ, la carte (pas encore renvoyée par le robot) annonce celles du nettoyage précédent.
    old = {"completed_segments": [LIVING, KITCHEN]}
    steps = [(5, "cleaning", LIVING, old), (5, "cleaning", LIVING, {"completed_segments": []})]
    assert _follow(*steps, first=old) == set()
    assert _follow(*steps, (5, "cleaning", KITCHEN, {"completed_segments": [LIVING]}), first=old) == {LIVING}


async def _set(hass, state, room, minutes, **attributes):
    hass.states.async_set(
        VACUUM, state, {"started": True, "current_segment": room, "cleaning_time": minutes, "cleaned_area": minutes, **attributes}
    )
    await hass.async_block_till_done()


async def test_sent_with_the_map_whoever_was_watching(hass):
    """Aucune page ouverte pendant le séjour et la cuisine, puis une recharge : la page ouverte
    ensuite reçoit les pièces terminées ; un nouveau nettoyage repart de zéro."""
    entry = MockConfigEntry(domain=DOMAIN, title="Robot")
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("vacuum", DOMAIN, "AA_vacuum", config_entry=entry, suggested_object_id="robot")
    hass.states.async_set(VACUUM, "docked", {"started": False})
    task = TaskPasses(hass, entry.entry_id)
    task.start()
    hass.data.setdefault(DATA_TASKS, {})[entry.entry_id] = task
    stream = MapStream(hass, SimpleNamespace(device=None), 0, 0, lambda _s: None, entry.entry_id)
    now = [5000.0]

    def sent():
        return json.loads(stream._with_task('{"map":{}}')).get("task", {}).get("done")

    with patch.object(task_rooms.time, "monotonic", lambda: now[0]):
        await _set(hass, "cleaning", LIVING, 0)
        assert sent() is None
        now[0] += LONG
        await _set(hass, "cleaning", KITCHEN, 10)
        now[0] += LONG
        await _set(hass, "cleaning", BEDROOM, 20)
        assert sent() == [LIVING, KITCHEN]
        now[0] += LONG
        await _set(hass, "returning", KITCHEN, 30)
        await _set(hass, "docked", LIVING, 30, docked=True)
        assert sent() == [LIVING, KITCHEN]
        # Robot injoignable un moment : rien n'est oublié.
        hass.states.async_set(VACUUM, "unavailable", {})
        now[0] += LONG
        await _set(hass, "cleaning", BEDROOM, 31)
        assert sent() == [LIVING, KITCHEN]
        # Nouveau nettoyage lancé sans passer par l'arrêt : temps reparti de zéro.
        await _set(hass, "cleaning", BEDROOM, 0)
        assert sent() is None
    task.stop()
