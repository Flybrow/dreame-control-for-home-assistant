"""Automatisations de Home Assistant qui lancent un nettoyage du robot, et ce qu'il faut pour
prévoir leur prochain départ (control/next_cleaning.py). Lecture seule."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.automation import (
    DATA_COMPONENT as AUTOMATIONS,
    automations_with_device,
    automations_with_entity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .devices import known_device_ids, robot_devices
from .targets import action_aims_at

# Actions qui lancent un nettoyage.
CLEAN_SERVICES = frozenset(
    {
        "vacuum.start",
        "vacuum.clean_area",
        *(f"{domain}.vacuum_{name}" for domain in ("dreame_control", "dreame_vacuum") for name in ("clean_segment", "clean_zone", "clean_spot", "start_shortcut")),
        # Zones de nettoyage nommées (propres à Dreame Control).
        "dreame_control.vacuum_clean_named_zone",
    }
)
# Même liste dans l'interface (frontend/src/views/days.ts) : vérifié par tests/test_ui_sync.py.
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


@dataclass
class Agenda:
    """Agenda d'une automatisation : seulement les heures écrites en clair (pas celles d'une
    entité ou d'un modèle), « HH:MM:SS » ; jours : 0 = lundi."""

    # Déclencheurs horaires : (heures, jours).
    starts: list[tuple[list[str], list[int]]] = field(default_factory=list)
    # Plages exigées par ses conditions : (jours, début, fin).
    windows: list[tuple[list[int], str | None, str | None]] = field(default_factory=list)
    # Étage exigé par la condition de carte du Planning (repère « dc:map »).
    floor: int | None = None


def items(value: Any) -> list[Any]:
    """Valeurs d'un champ d'automatisation : absent, seul ou en liste."""
    return [] if value is None else value if isinstance(value, list) else [value]


def clock(value: Any) -> str | None:
    """« 7:30 », « 10:00:00 » → « HH:MM:SS » ; autre chose (entité, modèle…) : None."""
    match = re.fullmatch(r"(\d{1,2}):([0-5]\d)(?::([0-5]\d))?", value) if isinstance(value, str) else None
    if match is None or int(match[1]) > 23:
        return None
    return f"{int(match[1]):02d}:{match[2]}:{match[3] or '00'}"


def _days(node: dict[str, Any]) -> list[int]:
    """Jours d'un déclencheur ou d'une condition : tous s'il n'en dit rien, aucun si la liste est vide."""
    if "weekday" not in node:
        return list(range(7))
    return [WEEKDAYS.index(day) for day in items(node["weekday"]) if day in WEEKDAYS]


def _actions(node: Any) -> list[dict[str, Any]]:
    """Actions actives, celles des blocs (séquence, choix, si/sinon, en parallèle, répétition)
    comprises."""
    found = []
    for action in items(node):
        if not isinstance(action, dict) or action.get("enabled") is False:
            continue
        found.append(action)
        for key in ("sequence", "then", "else", "default", "parallel"):
            found.extend(_actions(action.get(key)))
        for block in (*items(action.get("choose")), action.get("repeat")):
            found.extend(_actions(block.get("sequence") if isinstance(block, dict) else None))
    return found


def _cleans(action: dict[str, Any]) -> bool:
    """L'action lance-t-elle un nettoyage ? Action « d'appareil » de HA (« Laisser … nettoyer »)
    comprise : elle appelle `vacuum.start`."""
    if action.get("domain") == "vacuum" and action.get("type") == "clean":
        return True
    return action.get("action", action.get("service")) in CLEAN_SERVICES


def _required(node: Any) -> list[dict[str, Any]]:
    """Conditions actives qui doivent toutes être vraies (liste du haut et blocs « et »)."""
    found = []
    for cond in items(node):
        if not isinstance(cond, dict) or cond.get("enabled") is False:
            continue
        if cond.get("condition") == "and":
            found.extend(_required(cond.get("conditions")))
        elif isinstance(cond.get("and"), list):
            found.extend(_required(cond["and"]))
        else:
            found.append(cond)
    return found


def agenda_of(raw: dict[str, Any], aims: Callable[[dict[str, Any]], bool] = lambda _action: True) -> Agenda | None:
    """Agenda d'une automatisation ; None si elle ne nettoie pas, ou seulement avec un autre robot
    (`aims` : l'action vise-t-elle celui-ci ?)."""
    if not any(_cleans(a) and aims(a) for a in _actions(raw.get("actions", raw.get("action")))):
        return None
    agenda = Agenda()
    for trig in items(raw.get("triggers", raw.get("trigger"))):
        if not isinstance(trig, dict) or trig.get("enabled") is False or trig.get("trigger", trig.get("platform")) != "time":
            continue
        if times := [t for t in map(clock, items(trig.get("at"))) if t]:
            agenda.starts.append((times, _days(trig)))
    for cond in _required(raw.get("conditions", raw.get("condition"))):
        if cond.get("condition") == "time":
            agenda.windows.append((_days(cond), clock(cond.get("after")), clock(cond.get("before"))))
        elif cond.get("alias") == "dc:map" and agenda.floor is None:
            floor = re.search(r"==\s*(\d+)", str(cond.get("value_template")))
            agenda.floor = int(floor[1]) if floor else None
    return agenda


def cleaning_automations(hass: HomeAssistant, entry_id: str, mac: str) -> dict[str, Agenda]:
    """Automatisations qui font nettoyer ce robot (identifiant d'entité → agenda), parmi celles qui
    citent l'un de ses appareils ou l'une de ses entités : mêmes règles que la recherche « éléments
    liés » de HA."""
    registry = er.async_get(hass)
    devices = robot_devices(hass, entry_id, mac)
    entities = [
        e for device in devices for e in er.async_entries_for_device(registry, device.id, include_disabled_entities=True)
    ]
    vacuums = {e.entity_id for e in entities if e.domain == "vacuum"}
    found = {
        *(a for device_id in known_device_ids(devices) for a in automations_with_device(hass, device_id)),
        *(a for entity in entities for a in automations_with_entity(hass, entity.entity_id)),
    }

    def aims(action: dict[str, Any]) -> bool:
        # Deux robots dans une automatisation (« si celui du bas est rentré, lancer celui du
        # haut ») : elle est liée aux deux, mais n'en fait partir qu'un.
        return action_aims_at(hass, action, vacuums)

    component = hass.data.get(AUTOMATIONS)
    agendas = {}
    for entity_id in sorted(found):
        entity = component.get_entity(entity_id) if component is not None else None
        # Configuration telle qu'écrite (comme `automation/config`) ; None si elle est invalide.
        raw = entity.raw_config if entity is not None else None
        if raw is not None and (agenda := agenda_of(raw, aims)) is not None:
            agendas[entity_id] = agenda
    return agendas
