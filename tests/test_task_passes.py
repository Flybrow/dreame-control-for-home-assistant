"""Nettoyage en cours : passages demandés depuis Home Assistant, temps passé sans hausse de surface.

Relevés réels (D10 Plus) : le robot annonce la surface distincte et fait ses passages pièce par
pièce ; pendant les passages supplémentaires d'une pièce, la surface ne bouge plus. L'interface a
besoin des passages demandés et de ce temps figé.
"""

from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr
from homeassistant.helpers import label_registry as lr

from custom_components.dreame_control import control
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import task_passes
from custom_components.dreame_control.control.map_stream import MapStream
from custom_components.dreame_control.control.targets import aims_at
from custom_components.dreame_control.control.task_passes import DATA_TASKS, TaskPasses, _repeats_of

from .ha_tools import MockConfigEntry, with_exclude

VACUUM = "vacuum.robot"


async def _tracker(hass, state="docked", attrs=None, *, device=False):
    entry = MockConfigEntry(domain=DOMAIN, title="D10 Plus")
    entry.add_to_hass(hass)
    device_id = None
    if device:
        device_id = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, "AA")}).id
    er.async_get(hass).async_get_or_create("vacuum", DOMAIN, "AA_vacuum", config_entry=entry, suggested_object_id="robot", device_id=device_id)
    hass.states.async_set(VACUUM, state, attrs or {})
    task = TaskPasses(hass, entry.entry_id)
    task.start()
    return task, entry


def _launch(hass, service="vacuum_clean_segment", target=None, **data):
    hass.bus.async_fire(EVENT_CALL_SERVICE, {"domain": DOMAIN, "service": service, "service_data": {**(target or {"entity_id": VACUUM}), **data}})


async def _clean(hass, minutes, area, started=True, state=None):
    hass.states.async_set(VACUUM, state or ("cleaning" if started else "docked"), {"started": started, "cleaning_time": minutes, "cleaned_area": area})
    await hass.async_block_till_done()


async def test_one_room_three_passes_real_run(hass):
    # 13/12 : Cuisine, 3 passages ; 19 m² atteints à 15 min, puis figés jusqu'à 36 min.
    task, _entry = await _tracker(hass)
    assert task.as_dict() is None
    _launch(hass, segments=[1], repeats=3)
    await _clean(hass, 0, 0)
    assert task.as_dict() == {"repeats": 3, "area_at": None, "stall": 0}
    for minutes, area in [(1, 1), (2, 3), (4, 5), (6, 10), (7, 11), (9, 13), (11, 15), (13, 17), (14, 18), (15, 19), (25, 19), (36, 19)]:
        await _clean(hass, minutes, area)
    # Période en cours (15 → 36) : déduite par l'interface de area_at, pas encore comptée.
    assert task.as_dict() == {"repeats": 3, "area_at": 15, "stall": 0}
    await _clean(hass, 36, 19, started=False)
    assert task.as_dict() is None
    task.stop()


async def test_two_rooms_two_passes_real_run(hass):
    # 12/12 : Séjour puis Cuisine, 2 passages chacune ; surface figée 23 → 35 (2e passage du Séjour).
    task, _entry = await _tracker(hass)
    _launch(hass, segments=[1, 2], repeats=2)
    series = [(0, 0), (1, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 6), (5, 7), (5, 8), (6, 9), (7, 10), (7, 11), (9, 12)]
    series += [(10, 13), (11, 14), (11, 15), (13, 16), (15, 17), (17, 18), (21, 19), (23, 20), (23, 21), (35, 22), (35, 23)]
    series += [(36, 25), (37, 27), (38, 28), (39, 30), (40, 32), (41, 33), (42, 34), (43, 35), (45, 37), (47, 38), (48, 39), (60, 39)]
    for minutes, area in series:
        await _clean(hass, minutes, area)
    # Écart de 4 min au 1er passage (3 min) + 2e passage du Séjour (11 min) ; celui de la Cuisine est en cours.
    assert task.as_dict() == {"repeats": 2, "area_at": 48, "stall": 14}
    task.stop()


async def test_time_reset_twice_at_start_keeps_the_passes(hass):
    # Départ : temps remis à zéro localement, puis l'ancienne valeur relue au robot, puis zéro.
    task, _entry = await _tracker(hass)
    _launch(hass, segments=[1], repeats=3)
    await _clean(hass, 0, 0)
    await _clean(hass, 36, 19)
    await _clean(hass, 0, 0)
    assert task.repeats == 3
    task.stop()


async def test_recharge_then_resume_keeps_the_task(hass):
    # Grand logement : retour à la base pour recharger, puis reprise (« started » reste vrai).
    task, _entry = await _tracker(hass)
    _launch(hass, segments=[1, 2], repeats=2)
    await _clean(hass, 0, 0)
    await _clean(hass, 40, 35)
    await _clean(hass, 40, 35, state="returning")
    await _clean(hass, 40, 35, state="docked")
    await _clean(hass, 41, 36)
    assert task.as_dict() == {"repeats": 2, "area_at": 41, "stall": 39}
    task.stop()


async def test_cleaning_started_elsewhere_has_unknown_passes(hass):
    # Appli Dreame, programmation du robot, vacuum.start : nombre de passages inconnu.
    task, _entry = await _tracker(hass)
    await _clean(hass, 0, 0)
    assert task.as_dict()["repeats"] is None
    task.stop()


async def test_launch_for_another_robot_or_service_or_too_old_or_used_is_ignored(hass):
    task, _entry = await _tracker(hass)
    _launch(hass, target={"entity_id": "vacuum.other"}, repeats=3)
    _launch(hass, service="vacuum_set_custom_cleaning", repeats=2)
    hass.bus.async_fire(EVENT_CALL_SERVICE, {"domain": "vacuum", "service": "start", "service_data": {"entity_id": VACUUM}})
    await _clean(hass, 0, 0)
    assert task.repeats is None
    await _clean(hass, 1, 1, started=False)
    with patch.object(task_passes.time, "monotonic", return_value=1000.0):
        _launch(hass, repeats=2)
        await hass.async_block_till_done()
    # Démarrage bien après le lancement (autre nettoyage) : pas pris pour lui.
    with patch.object(task_passes.time, "monotonic", return_value=1000.0 + task_passes.LAUNCH_WINDOW + 1):
        await _clean(hass, 0, 0)
    assert task.repeats is None
    # Lancement déjà servi : un départ suivant, même rapproché, ne le reprend pas.
    await _clean(hass, 1, 1, started=False)
    _launch(hass, repeats=3)
    await _clean(hass, 0, 0)
    assert task.repeats == 3
    await _clean(hass, 2, 2, started=False)
    await _clean(hass, 0, 0)
    assert task.repeats is None
    task.stop()


async def test_launch_during_a_cleaning_counts_only_if_the_robot_restarts(hass):
    task, _entry = await _tracker(hass, "cleaning", {"started": True, "cleaning_time": 15, "cleaned_area": 19})
    # Suivi commencé en plein nettoyage (Home Assistant redémarré) : rien de figé compté avant.
    assert task.as_dict() == {"repeats": None, "area_at": 15, "stall": 0}
    # Action refusée par le robot (autre étage…) : la tâche en cours ne change pas.
    _launch(hass, service="vacuum_clean_zone", zone=[[0, 0, 1, 1]], repeats=3)
    await _clean(hass, 16, 19)
    assert task.as_dict() == {"repeats": None, "area_at": 15, "stall": 0}
    # Acceptée : le robot repart (temps remis à zéro) sur la nouvelle tâche.
    await _clean(hass, 0, 0)
    await _clean(hass, 2, 1)
    assert task.as_dict() == {"repeats": 3, "area_at": 2, "stall": 0}
    task.stop()


async def test_state_without_started_attribute_and_bad_numbers(hass):
    # Ancien backend ou modèle sans « started » : état de l'aspirateur ; valeurs illisibles ignorées.
    task, _entry = await _tracker(hass)
    _launch(hass, repeats=2)
    hass.states.async_set(VACUUM, "cleaning", {"cleaning_time": "nan", "cleaned_area": "inf"})
    await hass.async_block_till_done()
    assert task.as_dict() == {"repeats": 2, "area_at": None, "stall": 0}
    # Autre entité, ou aspirateur retiré : rien ne change.
    hass.states.async_set("vacuum.other", "docked", {})
    hass.states.async_remove(VACUUM)
    await hass.async_block_till_done()
    assert task.as_dict() == {"repeats": 2, "area_at": None, "stall": 0}
    task.stop()


async def test_launch_by_device_area_floor_or_label(hass):
    # Automatisations de l'éditeur de HA : cible par appareil, pièce, étage ou étiquette.
    task, _entry = await _tracker(hass, device=True)
    item = er.async_get(hass).async_get(VACUUM)
    floor = fr.async_get(hass).async_create("Rez-de-chaussée")
    kitchen = ar.async_get(hass).async_create("Cuisine", floor_id=floor.floor_id)
    label = lr.async_get(hass).async_create("Ménage")
    dr.async_get(hass).async_update_device(item.device_id, area_id=kitchen.id, labels={label.label_id})
    targets = [
        {"device_id": item.device_id},
        {"area_id": [kitchen.id]},
        {"floor_id": floor.floor_id},
        {"label_id": label.label_id},
        {"entity_id": f"vacuum.x, {VACUUM}"},
    ]
    for target in targets:
        await _clean(hass, 1, 1, started=False)
        _launch(hass, target=target, repeats=2)
        await _clean(hass, 0, 0)
        assert task.repeats == 2, target
    await _clean(hass, 1, 1, started=False)
    _launch(hass, target={"area_id": "salon"}, repeats=2)
    await _clean(hass, 0, 0)
    assert task.repeats is None
    task.stop()


async def test_vacuum_renamed_or_missing(hass):
    task, _entry = await _tracker(hass)
    er.async_get(hass).async_update_entity(VACUUM, new_entity_id="vacuum.aspirateur")
    hass.states.async_set("vacuum.aspirateur", "docked", {"started": False})
    _launch(hass, target={"entity_id": "vacuum.aspirateur"}, repeats=3)
    hass.states.async_set("vacuum.aspirateur", "cleaning", {"started": True, "cleaning_time": 0, "cleaned_area": 0})
    await hass.async_block_till_done()
    assert task.repeats == 3
    task.stop()
    # Appareil sans aspirateur : rien de suivi, aucune erreur.
    entry = MockConfigEntry(domain=DOMAIN, title="Autre")
    entry.add_to_hass(hass)
    lone = TaskPasses(hass, entry.entry_id)
    lone.start()
    _launch(hass, repeats=2)
    await hass.async_block_till_done()
    assert lone.as_dict() is None
    lone.stop()


async def test_target_of_an_action(hass):
    await _tracker(hass)
    assert aims_at(hass, {"entity_id": "all"}, {VACUUM})
    assert not aims_at(hass, {"entity_id": "all"}, set())
    for other in ({}, {"entity_id": None}, {"entity_id": 3}, {"entity_id": "none"}, {"device_id": "x"}, {"entity_id": "vacuum.x"}):
        assert not aims_at(hass, other, {VACUUM}), other


@with_exclude
async def test_target_of_an_action_with_an_exception(hass):
    await _tracker(hass)
    robots = {VACUUM, "vacuum.autre"}
    for everything in ("all", [VACUUM, "vacuum.autre"]):
        spared = {"entity_id": everything, "exclude": {"entity_id": [VACUUM]}}
        assert not aims_at(hass, spared, {VACUUM}), everything
        assert aims_at(hass, spared, {"vacuum.autre"}) and aims_at(hass, spared, robots), everything


async def test_passes_survive_a_short_loss_of_connection(hass):
    """Robot injoignable quelques secondes (Wi-Fi) : le nettoyage continue. Au retour, ses
    passages étaient oubliés et l'avancement repartait sur un seul."""
    task, _entry = await _tracker(hass)
    _launch(hass, segments=[1], repeats=3)
    await _clean(hass, 0, 0)
    await _clean(hass, 1, 2)
    await _clean(hass, 2, 4)
    hass.states.async_set(VACUUM, "unavailable", {})
    await hass.async_block_till_done()
    await _clean(hass, 3, 4)
    assert task.as_dict() == {"repeats": 3, "area_at": 2, "stall": 0}
    # Nettoyage fini pendant la coupure : rien ne reste suivi.
    hass.states.async_set(VACUUM, "unavailable", {})
    await _clean(hass, 14, 16, started=False)
    assert task.as_dict() is None
    task.stop()


def test_repeats_of_numbers_lists_and_bad_values():
    assert _repeats_of(2) == 2
    assert _repeats_of("3") == 3
    assert _repeats_of([1, 3, 2]) == 3
    assert _repeats_of([None, ""]) is None
    assert _repeats_of("deux") is None


async def test_map_stream_sends_the_task_with_the_map(hass):
    task, entry = await _tracker(hass)
    hass.data.setdefault(DATA_TASKS, {})[entry.entry_id] = task
    _launch(hass, repeats=3)
    await _clean(hass, 0, 0)
    await _clean(hass, 15, 19)
    stream = MapStream(hass, SimpleNamespace(device=None), 0, lambda _s: None, entry.entry_id)
    assert stream._with_task('{"map":{},"names":{}}') == '{"map":{},"names":{},"task":{"repeats": 3, "area_at": 15.0, "stall": 14.0}}'
    # Hors nettoyage, sans suivi (autre flux) ou sans carte : rien d'ajouté.
    assert stream._with_task(None) is None
    await _clean(hass, 15, 19, started=False)
    assert stream._with_task('{"map":{}}') == '{"map":{}}'
    assert MapStream(hass, SimpleNamespace(device=None), 0, lambda _s: None)._with_task('{"map":{}}') == '{"map":{}}'
    task.stop()


async def test_setup_and_unload_follow_the_task(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="D10 Plus")
    entry.add_to_hass(hass)
    with patch.object(control, "Notifier"), patch.object(control, "async_setup_assist", return_value=lambda: None):
        await control.async_setup_entry_control(hass, entry)
    tracked = hass.data[DATA_TASKS][entry.entry_id]
    assert isinstance(tracked, TaskPasses)
    with patch.object(tracked, "stop") as stop:
        control.async_unload_entry_control(hass, entry)
    stop.assert_called_once()
    assert entry.entry_id not in hass.data[DATA_TASKS]


async def test_tracking_failure_does_not_fail_the_entry(hass, caplog):
    entry = MockConfigEntry(domain=DOMAIN, title="D10 Plus")
    entry.add_to_hass(hass)
    with patch.object(control, "Notifier"), patch.object(control, "async_setup_assist", return_value=lambda: None), patch.object(
        control, "TaskPasses", side_effect=RuntimeError("bus indisponible")
    ):
        await control.async_setup_entry_control(hass, entry)
    assert "Cleaning passes not tracked" in caplog.text
