"""Résultat d'une restauration de carte (code amont patché par la synchro) : vrai pilote, seuls le
robot et le temps sont simulés."""

import asyncio
from functools import partial
from types import SimpleNamespace

import pytest

from custom_components.dreame_control.control import robot_ops
from custom_components.dreame_control.dreame.types import (
    DreameVacuumMapRecoveryStatus as Status,
    DreameVacuumProperty as P,
    RecoveryMapInfo,
)

from .map_robot import MapRobot, floor

IDLE, RUNNING, SUCCESS, FAIL = Status.IDLE.value, Status.RUNNING.value, Status.SUCCESS.value, Status.FAIL.value
STATUS = P.MAP_RECOVERY_STATUS


class _Hass:
    async def async_add_executor_job(self, fn, *args):
        return fn(*args)


@pytest.mark.parametrize(
    ("before", "result", "cleared"),
    [
        (IDLE, SUCCESS, False),
        (IDLE, FAIL, False),
        # Même résultat que la restauration précédente : 60 s d'attente, puis « pas encore
        # confirmée », même pour un échec.
        (SUCCESS, SUCCESS, False),
        (FAIL, FAIL, False),
        # Résultat effacé par le robot dès qu'il l'a donné : le pilote le relit aussitôt, l'état
        # est déjà revenu « au repos » quand on le regarde.
        (IDLE, SUCCESS, True),
        (IDLE, FAIL, True),
    ],
)
async def test_real_result_is_known_at_once(monkeypatch, before, result, cleared):
    robot = MapRobot(monkeypatch, [floor(1)], 1)
    device, clock, state = robot.device, [0], [before]
    device._ready, device._update_callback = True, lambda: None
    device.data[STATUS.value] = before

    def receive(*_a, **_k):
        state[0] = RUNNING
        return [{"code": 0}]

    def answer(properties, **_):
        assert [item["did"] for item in properties] == [str(STATUS.value)]
        value = state[0]
        if cleared and value == result:
            state[0] = IDLE
        return [{**properties[0], "code": 0, "value": value}]

    device._protocol.device = None
    device._protocol.set_property, device._protocol.get_properties = receive, answer

    version = RecoveryMapInfo(1, 1, "raw", None, "backup", 1)
    version.map_data = floor(1, [(1, 1, 9, 9)])
    device.status.map_data_list[1].recovery_map_list = [version]
    device.recovery_map_file = lambda *_: (b"x", "https://files.example/x", "backup")

    async def sleep(_):
        clock[0] += 1
        if clock[0] == 5:  # le robot a fini
            state[0] = result
        if clock[0] % 2 == 0:  # relevé du pilote lui-même
            device._request_properties([STATUS])

    monkeypatch.setattr(robot_ops, "asyncio", SimpleNamespace(sleep=sleep, Lock=asyncio.Lock))
    monkeypatch.setattr(robot_ops, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    restoring = robot_ops.restore_map(_Hass(), device, partial(device.restore_map, 1, 1))
    try:
        if result == SUCCESS:
            assert await restoring is True
        else:
            with pytest.raises(robot_ops.RobotError, match="could not restore"):
                await restoring
            # Le pilote montrait déjà la version demandée : la vraie carte est relue.
            assert robot.maps._need_new_map and robot.maps._need_map_list_request
    finally:
        device.disconnect()
    assert clock[0] <= 6


@pytest.mark.parametrize("content", [None, b"illisible"], ids=["fichier absent", "fichier illisible"])
def test_a_version_that_cannot_be_read_is_still_restored(monkeypatch, content):
    """Le robot a accepté : l'échec était annoncé et, pour un autre étage, l'étage d'avant resélectionné
    en pleine restauration. Seul l'affichage attend la vraie carte."""
    robot = MapRobot(monkeypatch, [floor(1)], 1)
    device = robot.device
    device.data[STATUS.value] = IDLE
    device._protocol.device = None
    device._protocol.set_property = lambda *_a, **_k: [{"code": 0}]
    robot.maps._get_interim_file_data = lambda *_: content
    device.status.map_data_list[1].recovery_map_list = [RecoveryMapInfo(1, 1, None, "version.gz", "backup", 1)]
    device.recovery_map_file = lambda *_: (b"x", "https://files.example/x", "backup")
    robot.maps._need_map_list_request = False
    try:
        assert device.restore_map(1, 1) == [{"code": 0}]
    finally:
        device.disconnect()
    assert robot.maps._need_map_list_request


def test_a_robot_without_an_account_is_restored_from_a_file(monkeypatch):
    """Sans compte, pas de gestionnaire de cartes : acceptée par le robot, la restauration finissait en erreur."""
    device = MapRobot(monkeypatch, [floor(1)], 1).device
    device.data[STATUS.value], device._map_manager = IDLE, None
    device._protocol.set_property = lambda *_a, **_k: [{"code": 0}]
    try:
        assert device.restore_map_from_file("https://files.example/x", 1) == [{"code": 0}]
    finally:
        device.disconnect()


def test_a_version_never_shown_is_displayed_once_restored(monkeypatch, caplog):
    """Restaurée sans aperçu : son fichier est lu à ce moment-là, et sa carte affichée aussitôt."""
    robot = MapRobot(monkeypatch, [floor(1)], 1)
    robot.floors[9] = floor(1, [(1, 1, 9, 9)])  # contenu du fichier de cette version
    asked = []
    robot.maps._get_interim_file_data = lambda name, *_: asked.append(name) or b"9"
    version = RecoveryMapInfo(1, 1, None, "version.gz", "backup", 1)
    robot.maps.editor.restore_map(version)
    assert asked == ["version.gz"]
    assert [(a.x0, a.y0, a.x2, a.y2) for a in robot.device.status.map_data_list[1].no_go_areas] == [(1, 1, 9, 9)]
    assert "Get Recovery Map Object failed" not in caplog.text
