"""Carte en direct : quand elle est renvoyée, et à qui."""

import threading
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from custom_components.dreame_control.control.map_stream import MapStream, async_subscribe
from custom_components.dreame_control.control.task_passes import DATA_TASKS
from tests.test_map_stream import _coordinator


@pytest.mark.parametrize("change", ["position", "état"])
async def test_map_sent_again_when_only_the_robot_changes(hass, change):
    """Même image de carte, mais le robot a bougé ou change d'état (lavage, vidage) : renvoyée."""
    coordinator, map_data, listeners = _coordinator()
    map_data.robot_position = SimpleNamespace(x=0, y=0, a=0)
    got = []
    with patch.object(MapStream, "_build", lambda _self, device, data: f"{data.robot_position.x}/{device.status.robot_status}"):
        stop = async_subscribe(hass, "e", coordinator, 1, 0, got.append)
        await hass.async_block_till_done()
        listeners[0]()
        await hass.async_block_till_done()
        # Rien n'a changé : rien n'est renvoyé.
        assert got == ["0/0"]
        if change == "position":
            map_data.robot_position = SimpleNamespace(x=50, y=0, a=0)
        else:
            coordinator.device.status.robot_status = 3
        listeners[0]()
        await hass.async_block_till_done()
        stop()
    assert got[1:] == ["50/0" if change == "position" else "0/3"]


async def test_change_during_a_render_is_rendered_next(hass):
    """Carte modifiée pendant un calcul : recalculée aussitôt après (sinon la dernière image d'un
    nettoyage ne s'afficherait pas, faute de mise à jour suivante)."""
    coordinator, map_data, listeners = _coordinator()
    started, release = threading.Event(), threading.Event()

    def build(_self, _device, data):
        frame = data.frame_id
        if frame == 1:
            started.set()
            release.wait(5)
        return f"frame{frame}"

    got = []
    with patch.object(MapStream, "_build", build):
        stop = async_subscribe(hass, "e", coordinator, 1, 0, got.append)
        await hass.async_add_executor_job(started.wait, 5)
        map_data.frame_id = 2
        listeners[0]()
        release.set()
        await hass.async_block_till_done()
        stop()
    assert got == ["frame1", "frame2"]


async def test_two_robots_and_two_maps_have_their_own_stream(hass):
    """Deux robots, ou deux cartes d'un même robot, ouverts ensemble : chacun reçoit SA carte."""

    def coordinator(robot):
        fake, _map_data, _listeners = _coordinator()
        fake.device.get_map = lambda index: SimpleNamespace(map_id=f"{robot}{index}", frame_id=1, last_updated=1, robot_position=None)
        return fake

    one, two = coordinator("A"), coordinator("B")
    got = {"A1": [], "A2": [], "B1": []}
    with patch.object(MapStream, "_build", lambda _self, _device, data: data.map_id):
        stops = [
            async_subscribe(hass, "a", one, 1, 0, got["A1"].append),
            async_subscribe(hass, "a", one, 2, 0, got["A2"].append),
            async_subscribe(hass, "b", two, 1, 0, got["B1"].append),
        ]
        await hass.async_block_till_done()
        for stop in stops:
            stop()
    assert got == {name: [name] for name in got}


async def test_live_map_carries_the_passes_of_its_robot(hass):
    """Abonnement réel (pas _with_task seul) : le nettoyage suivi pour CET appareil part avec sa carte."""
    coordinator, _map_data, _listeners = _coordinator()
    hass.data[DATA_TASKS] = {"e": SimpleNamespace(as_dict=lambda: {"repeats": 3}), "autre": SimpleNamespace(as_dict=lambda: {"repeats": 1})}
    got = []
    with patch.object(MapStream, "_build", lambda *_args: '{"map":{},"names":{}}'):
        stop = async_subscribe(hass, "e", coordinator, 1, 0, got.append)
        await hass.async_block_till_done()
        stop()
    assert got == ['{"map":{},"names":{},"task":{"repeats": 3}}']
