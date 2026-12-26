"""Modèles écrits par l'éditeur du Planning (interface TypeScript), évalués par Home Assistant."""

import re
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util

from custom_components.dreame_control.dreame.device import DreameVacuumDeviceStatus
from custom_components.dreame_control.dreame.types import CleaningHistory

BUILD = Path(__file__).parents[1] / "frontend" / "src" / "views" / "automation-build.ts"
HISTORY = "sensor.robot_history"


def _template(name: str, **values: str) -> str:
    """Modèle que construit la fonction `name` de l'interface (textes entre accents graves, mis bout à bout)."""
    body = re.search(rf"const {name} = \(.*?\): string =>(.*?);\n", BUILD.read_text(encoding="utf-8"), re.S)
    assert body, f"{name} introuvable dans {BUILD.name}"
    text = "".join(re.findall(r"`([^`]*)`", body.group(1)))
    for key, value in values.items():
        text = text.replace("${" + key + "}", value)
    assert "${" not in text
    return text


def _publish(hass, cleanings) -> None:
    """Capteur d'historique comme le publie le pilote : (début, minutes, m², terminé), le plus récent d'abord."""
    history = []
    for start, minutes, area, completed in cleanings:
        item = CleaningHistory([], {})
        item.date = datetime.fromtimestamp(start.timestamp())
        item.cleaning_time, item.cleaned_area, item.completed = minutes, area, completed
        history.append(item)
    capability = SimpleNamespace(self_wash_base=False, pet_detective=False)
    status = SimpleNamespace(_cleaning_history=history, _cleaning_history_attrs=None, _capability=capability)
    attributes = DreameVacuumDeviceStatus.cleaning_history.fget(status) or {}
    state = cleanings[0][0].isoformat() if cleanings else "unknown"
    hass.states.async_set(HISTORY, state, {**attributes, "friendly_name": "Historique", "count": 3})


@pytest.mark.parametrize(
    ("cleanings", "starts"),
    [
        ([], True),
        ([("yesterday", 40, 39, True)], True),
        ([("midnight", 40, 39, True)], False),
        # Départ annulé tout de suite : pas un nettoyage, quel que soit son rang.
        ([("today", 0, 0, False), ("yesterday", 40, 39, True)], True),
        ([("today", 0, 0, None)], True),
        ([("today", 0, 0, False), ("midnight", 40, 39, True)], False),
        # Court ou interrompu, mais réel (mêmes règles que l'Historique : isCancelled).
        ([("today", 12, 9, False)], False),
        ([("today", 0, 1, False)], False),
        ([("today", 0, 0, True)], False),
    ],
)
async def test_not_twice_a_day(hass, freezer, cleanings, starts):
    """« Pas deux fois par jour » : la programmation part si rien n'a été nettoyé aujourd'hui."""
    freezer.move_to("2026-12-07 20:00:00+00:00")
    midnight = dt_util.start_of_local_day()
    when = {"today": midnight + timedelta(hours=9), "midnight": midnight, "yesterday": midnight - timedelta(seconds=1)}
    _publish(hass, [(when[start], *rest) for start, *rest in cleanings])
    assert Template(_template("notTodayTemplate", history=HISTORY), hass).async_render() is starts


@pytest.mark.parametrize("state", [None, "unknown", "unavailable"])
async def test_not_twice_a_day_without_history(hass, caplog, state):
    """Capteur absent (désactivé, renommé) ou sans valeur : la programmation part, sans erreur au journal."""
    if state:
        hass.states.async_set(HISTORY, state)
    assert Template(_template("notTodayTemplate", history=HISTORY), hass).async_render() is True
    assert HISTORY not in caplog.text and "emplate" not in caplog.text
