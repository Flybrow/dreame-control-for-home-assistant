"""Historique des nettoyages lu par le pilote (code amont patché par la synchro)."""

import json
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import (
    DreameVacuumProperty as P,
    DreameVacuumPropertyMapping as MAPPING,
    DreameVacuumStatus as S,
    DreameVacuumTaskStatus as T,
)
from custom_components.dreame_control.sensor import SENSORS

from .map_robot import MapRobot, floor

NOON = int(time.mktime((2026, 12, 20, 12, 0, 0, 0, 0, -1)))
SUMMER, WINTER = 1752478200, 1736843400  # 14 juillet et 14 janvier 2025, 9 h 30 à Paris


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


@pytest.fixture
def paris(monkeypatch):
    """Fuseau à heure d'été (Windows ne sait pas en changer : il garde celui de la machine)."""
    with monkeypatch.context() as patched:
        patched.setenv("TZ", "Europe/Paris")
        getattr(time, "tzset", lambda: None)()
        yield
    getattr(time, "tzset", lambda: None)()


@pytest.mark.usefixtures("paris")
@pytest.mark.parametrize("start", [SUMMER, WINTER], ids=["été", "hiver"])
def test_past_dates_keep_the_time_they_had(device, monkeypatch, start):
    """Premier et dernier nettoyages, dernière ronde : avec le décalage horaire de leur jour. L'amont leur
    donnait celui d'aujourd'hui : une date d'été, vue en hiver, avait une heure de trop."""
    monkeypatch.setattr(type(device.capability), "cruising", True)
    device._protocol.cloud.get_device_event.return_value = [_event(start - NOON, 35, 28)]
    device._request_cleaning_history()
    first = next(sensor for sensor in SENSORS if sensor.property_key is P.FIRST_CLEANING_DATE)
    assert first.value_fn(start, None).timestamp() == start
    assert device.status.last_cleaning_time.timestamp() == start
    assert device.status.last_cruising_time.timestamp() == start


@pytest.mark.usefixtures("paris")
@pytest.mark.parametrize("known", [{"last_updated": SUMMER + 0.5}, {"last_updated": None, "timestamp_ms": SUMMER * 1000}], ids=["heure", "millisecondes"])
def test_dates_of_the_maps_carry_their_time_zone(monkeypatch, known):
    """Attributs `updated_at` (caméra) et `maps` (aspirateur) : sans fuseau, Home Assistant et le navigateur les
    lisaient chacun à leur heure. Et une date connue en millisecondes seulement arrêtait la lecture des attributs."""
    device = MapRobot(monkeypatch, [floor(3)], 3).device
    device.info = SimpleNamespace(version="4.3.9_1234", ap=None)
    saved = device.status.map_data_list[3]
    vars(saved).update(known)
    dates = [device.status.attributes["maps"][0]["date"]]
    if saved.last_updated:
        dates.append(saved.as_dict()["updated_at"])
    assert [(date.tzinfo is not None, int(date.timestamp())) for date in dates] == [(True, SUMMER)] * len(dates)
