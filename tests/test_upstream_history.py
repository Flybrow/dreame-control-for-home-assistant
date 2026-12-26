"""Historique des nettoyages lu par le pilote (code amont patché par la synchro)."""

import json
import time
from unittest.mock import MagicMock

import pytest

from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import (
    DreameVacuumProperty as P,
    DreameVacuumPropertyMapping as MAPPING,
    DreameVacuumStatus as S,
    DreameVacuumTaskStatus as T,
)

NOON = int(time.mktime((2026, 12, 20, 12, 0, 0, 0, 0, -1)))


def _event(second, minutes, area, status=S.CLEANING):
    """Nettoyage parti à 12:00:`second`, tel que le cloud le rend."""
    values = {
        P.STATUS: status.value,
        P.CLEANING_TIME: minutes,
        P.CLEANED_AREA: area,
        P.SUCTION_LEVEL: 1,
        P.CLEANING_START_TIME: NOON + second,
        P.CLEAN_LOG_FILE_NAME: f"log/{second}.txt",
        P.CLEAN_LOG_STATUS: int(minutes > 0),
        P.WATER_TANK: 0,
    }
    return {"value": json.dumps([{"piid": MAPPING[prop]["piid"], "value": value} for prop, value in values.items()])}


@pytest.fixture
def device():
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device._protocol = MagicMock(dreame_cloud=False, prefer_cloud=False)
    device._protocol.cloud.connected = True
    device.schedule_update = MagicMock()
    device.data.update({P.CLEANING_COUNT.value: 2, P.FIRST_CLEANING_DATE.value: NOON, P.TASK_STATUS.value: T.COMPLETED.value})
    device._cleaning_history_update = -1
    return device


def test_two_starts_within_a_minute_are_both_listed(device):
    # Départ annulé puis relancé aussitôt : le vrai nettoyage disparaissait de l'historique.
    device._protocol.cloud.get_device_event.return_value = [_event(40, 35, 28), _event(5, 0, 0)]  # du plus récent
    device._request_cleaning_history()
    entries = device.status.cleaning_history
    assert [(e["timestamp"] - NOON, e["cleaning_time"]) for e in entries.values()] == [(40, "35 min"), (5, "0 min")]
    real, cancelled = entries
    assert cancelled == f"{real}:05"  # le vrai garde son nom habituel, lu par les modèles de l'utilisateur


def test_end_of_a_task_only_reads_the_names_of_the_kept_maps(device):
    # Avant : toutes les cartes gardées étaient copiées (2 s de calcul à chaque fin).
    class Map:
        def __deepcopy__(self, _memo):
            raise AssertionError("carte copiée pour rien")

    device._ready = True
    device.history_map = MagicMock()
    device._protocol.cloud.get_device_event.return_value = [_event(40, 35, 28)]
    device.status._history_map_data = {"log/40.txt": Map(), "log/1.txt": Map()}
    device._request_cleaning_history()
    assert list(device.status._history_map_data) == ["log/40.txt"]
