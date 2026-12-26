"""Fin de tâche commandée depuis HA (Arrêter, Retour à la base) : une seule fin, pas de faux départ.

Vraies classes du pilote (patché par la synchro) et du coordinateur, relevés simulés.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from custom_components.dreame_control.coordinator import DreameVacuumDataUpdateCoordinator
from custom_components.dreame_control.dreame import device as device_module
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import (
    DreameVacuumActionMapping,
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
        device._protocol.get_properties = lambda batch, timeout=None: []
        device._protocol.action.return_value = {"code": 0}
        device.schedule_update = MagicMock()
        self.events, self.notifications = [], []
        coordinator = SimpleNamespace(
            _device=device,
            _completion_announced=False,
            hass=SimpleNamespace(config=SimpleNamespace(language="fr")),
            _create_persistent_notification=lambda text, _id: self.notifications.append(text),
            _fire_event=lambda _name, job: self.events.append("fin" if job["completed"] else "départ"),
            _localize_notification=lambda key: key,
        )
        coordinator._task_status_changed = lambda old: DreameVacuumDataUpdateCoordinator._task_status_changed(coordinator, old)
        device.listen(coordinator._task_status_changed, P.TASK_STATUS)
        device.listen(lambda old: DreameVacuumDataUpdateCoordinator._cleaning_again(coordinator, old), P.STATUS)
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

    def reads_before_receiving(self, order, **values):
        """Relevé demandé et reçu pendant l'envoi d'`order` : le robot ne l'a pas encore."""

        def send(*_):
            self.device._protocol.get_properties = lambda batch, timeout=None: self.answer(**values)
            self.device._request_properties([P[name] for name in values])
            return {"code": 0}

        self.device._protocol.action.side_effect = send
        order()
        self.device._protocol.action.side_effect = None

    @property
    def orders(self):
        """Ordres envoyés au robot, par leur nom."""
        names = {(m["siid"], m["aiid"]): action.name for action, m in DreameVacuumActionMapping.items() if "aiid" in m}
        return [names[call.args[:2]] for call in self.device._protocol.action.call_args_list]

    @property
    def area_and_time(self):
        return self.device.get_property(P.CLEANED_AREA), self.device.get_property(P.CLEANING_TIME)


@pytest.mark.parametrize("repeated", [T.SEGMENT_CLEANING, T.SEGMENT_CLEANING_PAUSED])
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


@pytest.mark.parametrize("order", ["stop", "return_to_base"])
def test_reading_made_while_the_order_is_on_its_way_is_ignored(order):
    # La fin de tâche lit les consommables avant l'envoi de l'ordre : le minuteur a le temps de relever.
    robot = Robot()
    robot.reads_before_receiving(getattr(robot.device, order), STATUS=S.SEGMENT_CLEANING, TASK_STATUS=T.SEGMENT_CLEANING)
    assert robot.events == ["fin"]
    assert not robot.device.status.started
    # Le robot a répondu : le relevé suivant compte.
    robot.reads_while(lambda: None, STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.device.get_property(P.STATUS) == S.CHARGING.value
    assert robot.events == ["fin"] and len(robot.notifications) == 1


@pytest.mark.parametrize("paused", [T.DOCKING_PAUSED, T.SEGMENT_DOCKING_PAUSED])
def test_a_return_paused_on_the_robot_is_resumed_by_start(paused):
    # Pas une répétition de l'ancienne tâche : ignoré, « Démarrer » lançait un nettoyage complet.
    robot = Robot()
    robot.device.return_to_base()
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=paused)
    assert robot.device.status.returning_paused
    robot.device._protocol.action.reset_mock()
    robot.device.start()
    assert robot.orders == ["CHARGE"]


def test_a_return_paused_from_ha_is_resumed_by_start():
    robot = Robot()
    robot.device.return_to_base()
    robot.reads_before_receiving(robot.device.pause, STATUS=S.BACK_HOME, TASK_STATUS=T.COMPLETED)
    assert robot.device.status.returning_paused
    robot.device._protocol.action.reset_mock()
    robot.device.start()
    assert robot.orders == ["CHARGE"]


@pytest.mark.parametrize("task", [T.SEGMENT_CLEANING, T.COMPLETED], ids=["ancienne tâche", "terminé"])
@pytest.mark.parametrize("paused", [T.DOCKING_PAUSED, T.SEGMENT_DOCKING_PAUSED, T.SEGMENT_CLEANING_PAUSED])
@pytest.mark.parametrize("from_ha", [True, False], ids=["depuis HA", "sur le robot"])
def test_a_return_paused_then_resumed_announces_nothing_more(task, paused, from_ha):
    # Le retour repris, le robot redonne le nom de son ancienne tâche : « Nettoyage terminé » en double.
    robot = Robot()
    robot.device.return_to_base()
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=task)
    if from_ha:
        robot.device.pause()
    robot.reads(STATUS=S.PAUSED if from_ha else S.BACK_HOME, TASK_STATUS=paused)
    if from_ha and paused is not T.SEGMENT_CLEANING_PAUSED:  # sinon « Démarrer » relance le nettoyage
        robot.device.start()
    robot.reads(STATUS=S.BACK_HOME, TASK_STATUS=task)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin"]
    assert len(robot.notifications) == 1


@pytest.mark.parametrize(
    "readings",
    [
        [{"STATUS": S.CLEANING, "TASK_STATUS": T.AUTO_CLEANING}],
        [{"TASK_STATUS": T.AUTO_CLEANING}, {"STATUS": S.CLEANING}],  # messages séparés (comptes Dreame / Mova)
        [{"STATUS": S.CLEANING}, {"TASK_STATUS": T.AUTO_CLEANING}],
    ],
    ids=["ensemble", "tâche d'abord", "statut d'abord"],
)
def test_a_new_cleaning_started_during_a_paused_return_is_announced(readings):
    robot = Robot()
    robot.device.return_to_base()
    robot.device.pause()
    robot.reads(STATUS=S.PAUSED, TASK_STATUS=T.DOCKING_PAUSED)
    for reading in readings:  # lancé depuis l'appli
        robot.reads(**reading)
    assert robot.events == ["fin", "départ"]
    robot.reads(CLEANED_AREA=20, CLEANING_TIME=30)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin", "départ", "fin"]
    assert "20 m² en 30 min" in robot.notifications[1]


def test_a_cleaning_first_seen_paused_is_announced_when_it_resumes():
    # Lancé puis mis en pause depuis l'appli entre deux relevés, après une fin déjà annoncée.
    robot = Robot()
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    robot.reads(STATUS=S.PAUSED, TASK_STATUS=T.AUTO_CLEANING_PAUSED)
    robot.reads(STATUS=S.CLEANING, TASK_STATUS=T.AUTO_CLEANING)
    robot.reads(CLEANED_AREA=20, CLEANING_TIME=30)
    robot.reads(STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.events == ["fin", "départ", "fin"]
    assert "20 m² en 30 min" in robot.notifications[1]


def test_state_is_read_again_when_the_order_never_ends():
    # Erreur avant l'envoi : les relevés ne sont pas ignorés plus de 30 s.
    robot = Robot()
    clock = [device_module.time.monotonic()]
    with patch.object(device_module.time, "monotonic", lambda: clock[0]):
        robot.device._update_status(T.COMPLETED, S.STANDBY)
        for seconds, believed in ((5, False), (31, True)):
            clock[0] += seconds
            robot.reads_while(lambda: None, STATUS=S.ZONE_CLEANING, TASK_STATUS=T.ZONE_CLEANING)
            assert robot.device.status.started is believed


def test_state_is_read_right_after_a_go_to_stop():
    # « Aller à » terminé : l'arrêt est déjà envoyé quand l'état est noté.
    robot = Robot()
    robot.device.status.go_to_zone = device_module.GoToZoneSettings(
        x=0, y=0, stop=True, start=False, suction_level=None, water_level=None, cleaning_mode=None, size=1
    )
    robot.device._restore_go_to_zone(True)
    assert not robot.device.status.started
    robot.reads_while(lambda: None, STATUS=S.CHARGING, TASK_STATUS=T.COMPLETED)
    assert robot.device.get_property(P.STATUS) == S.CHARGING.value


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
    robot.device._protocol.action.return_value = {"code": -1}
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
