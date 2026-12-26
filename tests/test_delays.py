"""Délais écrits en chiffres. Les tests de chaque module avancent l'horloge de la constante qu'ils
vérifient (RECENT_S + 1, RETRY_S + 1, MAP_KEEPALIVE + 1, LAUNCH_WINDOW + 1) : ils resteraient verts
quelle que soit sa valeur."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.dreame_control.control import notifier as notifier_module
from custom_components.dreame_control.control import robot_schedules, task_passes
from custom_components.dreame_control.control.map_stream import MapStream, async_subscribe
from tests.test_map_stream import _coordinator
from tests.test_notifier import _setup
from tests.test_robot_schedules import REAL, _StaleRobot, _send
from tests.test_task_passes import _clean, _launch, _tracker


async def test_change_made_in_the_dreame_app_a_minute_later_is_kept(hass, hass_ws_client):
    """Une minute après une écriture, le robot fait foi : sinon une programmation recréée dans
    l'appli Dreame serait effacée par le changement suivant."""
    robot = _StaleRobot(REAL)
    clock = [1000.0]
    with patch.object(robot_schedules, "time", SimpleNamespace(monotonic=lambda: clock[0])):
        await _send(hass, hass_ws_client, robot, {"type": "dreame_control/robot_schedule/delete", "schedule_id": 3})
        clock[0] += 60
        robot.app(REAL)
        msg = await _send(hass, hass_ws_client, robot, {"type": "dreame_control/robot_schedule/toggle", "schedule_id": 1, "enabled": False})
    assert msg["success"], msg
    assert "3-0-23:10" in robot.writes[-1]


async def test_dead_target_left_alone_for_an_hour(hass):
    calls = []

    async def broken(call):
        calls.append(call)
        raise RuntimeError("appareil retiré")

    hass.services.async_register("notify", "mobile_app_phone", broken)
    notifier, listeners = await _setup(hass)
    notifier._settings.data["todo_entity"] = None
    hass.states.async_set("sensor.robot_filter", "5", {"friendly_name": "Filtre", "unit_of_measurement": "%"})
    now = 1000.0
    with patch.object(notifier_module, "_monotonic", lambda: now):
        for minutes, expected in ((0, 1), (55, 1), (10, 2)):
            now += minutes * 60
            listeners[0]()
            await hass.async_block_till_done()
            assert len(calls) == expected, minutes
    notifier.stop()


async def test_live_map_asked_again_within_a_minute(hass):
    """Carte ouverte, robot au repos : redemandée au robot au moins une fois par minute."""
    coordinator, _map_data, _listeners = _coordinator()
    asked = []
    coordinator.device.update_map = lambda: asked.append(1)
    with patch.object(MapStream, "_build", lambda *_args: "frame"):
        stop = async_subscribe(hass, "e", coordinator, 0, 0, lambda _p: None)
        # Demande faite en tâche de fond : async_block_till_done() seul ne l'attend pas.
        await hass.async_block_till_done(wait_background_tasks=True)
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=60))
        await hass.async_block_till_done(wait_background_tasks=True)
        stop()
    assert len(asked) == 2


async def test_robot_that_leaves_a_minute_after_the_order_keeps_its_passes(hass):
    """Lavage de la serpillière avant le départ : le nettoyage commence bien après l'ordre."""
    task, _entry = await _tracker(hass)
    with patch.object(task_passes.time, "monotonic", return_value=1000.0):
        _launch(hass, segments=[1], repeats=3)
        await hass.async_block_till_done()
    with patch.object(task_passes.time, "monotonic", return_value=1060.0):
        await _clean(hass, 0, 0)
    assert task.repeats == 3
    task.stop()
