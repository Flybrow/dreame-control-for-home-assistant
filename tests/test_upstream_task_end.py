"""Fin de tâche commandée depuis HA (Arrêter, Retour à la base) : une seule fin, pas de faux départ.

Vraies classes du pilote (patché par la synchro) et du coordinateur, relevés simulés.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from custom_components.dreame_control.coordinator import DreameVacuumDataUpdateCoordinator
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import (
    DreameVacuumProperty as P,
    DreameVacuumStatus as S,
    DreameVacuumTaskStatus as T,
)


class Robot:
    """Robot en nettoyage de pièce depuis 15 minutes (12 m²), avec ce que HA en annonce."""

    def __init__(self):
        self.device = device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
        device.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
        device._protocol = MagicMock(cloud=None, dreame_cloud=False, prefer_cloud=False)  # aucun accès réseau
        device.schedule_update = MagicMock()
        device.call_action = MagicMock(return_value={"code": 0})
        self.events, self.notifications = [], []
        coordinator = SimpleNamespace(
            _device=device,
            _completion_announced=False,
            hass=SimpleNamespace(config=SimpleNamespace(language="fr")),
            _create_persistent_notification=lambda text, _id: self.notifications.append(text),
            _fire_event=lambda _name, job: self.events.append("fin" if job["completed"] else "départ"),
            _localize_notification=lambda key: key,
        )
        device.listen(lambda old: DreameVacuumDataUpdateCoordinator._task_status_changed(coordinator, old), P.TASK_STATUS)
        self.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED, CLEANED_AREA=22, CLEANING_TIME=34)
        self.reads(STATUS=S.SEGMENT_CLEANING, TASK_STATUS=T.SEGMENT_CLEANING)
        self.reads(CLEANED_AREA=12, CLEANING_TIME=15)
        assert self.events == ["départ"]
        self.events.clear()

    @staticmethod
    def answer(**values):
        return [{"did": str(P[k].value), "code": 0, "value": getattr(v, "value", v)} for k, v in values.items()]

    def reads(self, **values):
        self.device._handle_properties(self.answer(**values))

    def reads_while(self, order, **values):
        """Relevé demandé avant `order` et reçu après : il décrit l'état d'avant."""
        orders = [order]

        def get_properties(batch, timeout=None):
            if not orders:  # lectures lancées par l'ordre lui-même (consommables en fin de tâche)
                return []
            orders.pop()()
            return self.answer(**values)

        self.device._protocol.get_properties = get_properties
        self.device._request_properties([P[name] for name in values])

    @property
    def area_and_time(self):
        return self.device.get_property(P.CLEANED_AREA), self.device.get_property(P.CLEANING_TIME)


@pytest.mark.parametrize("repeated", [T.SEGMENT_CLEANING, T.SEGMENT_CLEANING_PAUSED, T.SEGMENT_DOCKING_PAUSED])
def test_return_to_base_ends_the_task_once(repeated):
    # Relevés réels d'un D10 Plus (2026-12-22) : « nettoyage de pièce » pendant tout le retour.
    robot = Robot()
    robot.device.return_to_base()
    assert robot.events == ["fin"]
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=repeated)
    robot.reads(TASK_STATUS=repeated)  # message séparé (comptes Dreame / Mova)
    assert not robot.device.status.started
    assert robot.area_and_time == (12, 15)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin"]
    assert len(robot.notifications) == 1 and "12 m² en 15 min" in robot.notifications[0]


@pytest.mark.parametrize("order", ["stop", "return_to_base"])
def test_reading_requested_before_the_order_is_ignored(order):
    robot = Robot()
    robot.reads_while(getattr(robot.device, order), STATUS=S.SEGMENT_CLEANING, TASK_STATUS=T.SEGMENT_CLEANING)
    assert not robot.device.status.started
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin"]
    assert len(robot.notifications) == 1


def test_start_is_not_undone_by_an_older_reading():
    # Même course au départ : le relevé « à la base, terminé » annonçait une fausse fin.
    robot = Robot()
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    robot.events.clear()
    robot.reads_while(
        lambda: robot.device._update_status(T.AUTO_CLEANING, S.CLEANING), STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED
    )
    assert robot.events == ["départ"]
    assert robot.device.status.started


def test_a_real_restart_on_the_way_home_is_a_new_task():
    robot = Robot()
    robot.device.return_to_base()
    # Relancé depuis l'appli pendant le retour : statut et tâche de nettoyage ensemble…
    robot.reads(TASK_STATUS=T.AUTO_CLEANING, STATUS=S.CLEANING)
    assert robot.device.status.started
    robot.reads(CLEANED_AREA=20, CLEANING_TIME=30)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin", "départ", "fin"]
    assert "20 m² en 30 min" in robot.notifications[1]


def test_task_read_after_a_failed_order_is_believed():
    # Ordre refusé : l'état d'avant est rétabli, et le relevé suivant compte normalement.
    robot = Robot()
    robot.device.call_action.return_value = {"code": -1}
    with pytest.raises(Exception):  # noqa: B017 - refus du pilote, son type n'importe pas ici
        robot.device.return_to_base()
    assert robot.device.status.started
    robot.reads_while(lambda: None, STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert not robot.device.status.started


def test_robot_that_goes_home_by_itself_is_unchanged():
    # Recharge en cours de tâche : la tâche n'a jamais été terminée ici, tout est pris tel quel.
    robot = Robot()
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=T.SEGMENT_DOCKING_PAUSED)
    assert robot.device.get_property(P.TASK_STATUS) == T.SEGMENT_DOCKING_PAUSED.value
    robot.reads(STATUS=S.SEGMENT_CLEANING, TASK_STATUS=T.SEGMENT_CLEANING)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin"]


@pytest.mark.parametrize("task", [T.FAST_MAPPING, T.CRUISING_POINT, T.RETURNING_INSTALL_MOP, T.STATION_CLEANING])
def test_other_tasks_on_the_way_home_are_believed(task):
    # Seules les tâches de nettoyage peuvent être une répétition ; les autres sont prises telles quelles.
    robot = Robot()
    robot.device.return_to_base()
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=task)
    assert robot.device.get_property(P.TASK_STATUS) == task.value
