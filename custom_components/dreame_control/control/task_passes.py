"""Nettoyage en cours : nombre de passages demandé, et temps passé sans que la surface augmente.

Le robot annonce la surface DISTINCTE nettoyée, et fait ses passages pièce par pièce (relevé
réel, D10 Plus : Séjour 1er passage puis 2e, ensuite Cuisine 1er puis 2e) : pendant les passages
supplémentaires d'une pièce, la surface ne bouge plus. L'interface estime alors l'avancement
d'après ce temps (voir frontend/src/views/progress.ts), avec :

- `repeats` : passages demandés au lancement depuis Home Assistant (interface, programmations,
  automatisations : actions `dreame_control.vacuum_clean_segment / _zone / _spot`) ; `None` si le
  nettoyage a été lancé autrement (appli Dreame, programmation du robot, `vacuum.start`) ;
- `area_at` : temps de nettoyage (min) à la dernière hausse de la surface ;
- `stall` : minutes de nettoyage déjà passées sans hausse de la surface (périodes closes ; celle
  en cours se déduit de `area_at`).

Tâche délimitée par l'attribut `started` de l'aspirateur (vrai pendant toute la tâche, recharge
en cours de route comprise). Envoyé avec la carte en direct (map_stream). Rien n'est gardé au
redémarrage de Home Assistant.
"""

from __future__ import annotations

import math
import time
from typing import Any

from homeassistant.const import EVENT_CALL_SERVICE, EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_registry import EVENT_ENTITY_REGISTRY_UPDATED

from ..const import DOMAIN
from .devices import vacuum_entity_id

DATA_TASKS = f"{DOMAIN}_tasks"
# Actions de nettoyage qui portent un nombre de passages.
REPEAT_SERVICES = {"vacuum_clean_segment", "vacuum_clean_zone", "vacuum_clean_spot"}
# Un lancement ne vaut que pour le nettoyage qui démarre dans ce délai (s).
LAUNCH_WINDOW = 120
# Écart normal entre deux hausses de surface au premier passage (min) : au-delà, temps figé.
GRACE_MIN = 2
IN_TASK = {"cleaning", "paused", "error"}


def _repeats_of(value: Any) -> int | None:
    """Passages d'un appel : un nombre, ou une liste par pièce (le plus grand)."""
    values = value if isinstance(value, list) else [value]
    try:
        found = [int(v) for v in values if v is not None and v != ""]
    except (TypeError, ValueError):
        return None
    return max(found) if found else None


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    return [str(v) for v in value] if isinstance(value, (list, tuple, set)) else []


class TaskPasses:
    """Suivi du nettoyage en cours d'un appareil."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._unsubs: list[CALLBACK_TYPE] = []
        # Dernier lancement demandé : (passages, heure), et s'il a déjà servi à un départ.
        self._launch: tuple[int | None, float] | None = None
        self._launch_used = False
        self.repeats: int | None = None
        self.area_at: float | None = None
        self.stall = 0.0
        self._area: float | None = None
        self._time: float | None = None
        self._in_task = False
        # Départ de la tâche en cours (horloge monotone).
        self._started_at = 0.0
        # Entité aspirateur, relue quand le registre change (aspirateur renommé) : tous les
        # changements d'état passent ici, le registre n'est pas relu à chacun.
        self._vacuum_id: str | None = None
        self._vacuum_known = False

    @property
    def _vacuum(self) -> str | None:
        if not self._vacuum_known:
            self._vacuum_id = vacuum_entity_id(self._hass, self._entry_id)
            self._vacuum_known = True
        return self._vacuum_id

    @callback
    def _on_registry(self, _event: Event) -> None:
        self._vacuum_known = False

    @callback
    def start(self) -> None:
        self._unsubs.append(self._hass.bus.async_listen(EVENT_CALL_SERVICE, self._on_call))
        self._unsubs.append(self._hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(self._hass.bus.async_listen(EVENT_ENTITY_REGISTRY_UPDATED, self._on_registry))
        if (vacuum := self._vacuum) and (state := self._hass.states.get(vacuum)):
            self._observe(state.state, state.attributes)

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    def as_dict(self) -> dict[str, Any] | None:
        """État envoyé à l'interface (rien hors nettoyage)."""
        if not self._in_task:
            return None
        return {"repeats": self.repeats, "area_at": self.area_at, "stall": self.stall}

    def _targets_vacuum(self, data: dict[str, Any]) -> bool:
        """L'action vise cet aspirateur : par son entité, son appareil, sa pièce, son étage ou une étiquette."""
        vacuum = self._vacuum
        if not vacuum:
            return False
        if vacuum in _as_list(data.get("entity_id")):
            return True
        item = er.async_get(self._hass).async_get(vacuum)
        if item is None:
            return False
        device = dr.async_get(self._hass).async_get(item.device_id) if item.device_id else None
        area_id = item.area_id or (device.area_id if device else None)
        area = ar.async_get(self._hass).async_get_area(area_id) if area_id else None
        labels = set(item.labels) | (set(device.labels) if device else set())
        return bool(
            (item.device_id and item.device_id in _as_list(data.get("device_id")))
            or (area_id and area_id in _as_list(data.get("area_id")))
            or (area and area.floor_id and area.floor_id in _as_list(data.get("floor_id")))
            or labels & set(_as_list(data.get("label_id")))
        )

    @callback
    def _on_call(self, event: Event) -> None:
        if event.data.get("domain") != DOMAIN or event.data.get("service") not in REPEAT_SERVICES:
            return
        data = event.data.get("service_data") or {}
        if not self._targets_vacuum(data):
            return
        # Pris en compte au départ du nettoyage, ou quand le robot repart (temps remis à zéro) :
        # une action refusée par le robot ne change pas la tâche en cours.
        self._launch = (_repeats_of(data.get("repeats", 1)), time.monotonic())
        self._launch_used = False

    @callback
    def _on_state(self, event: Event) -> None:
        if event.data.get("entity_id") != self._vacuum:
            return
        state = event.data.get("new_state")
        if state is not None:
            self._observe(state.state, state.attributes)

    def _fresh_launch(self) -> bool:
        return self._launch is not None and not self._launch_used and time.monotonic() - self._launch[1] <= LAUNCH_WINDOW

    def _new_task(self, restarted: bool = False) -> None:
        now = time.monotonic()
        if self._fresh_launch() and self._launch:
            self.repeats = self._launch[0]
        elif not (restarted and now - self._started_at <= LAUNCH_WINDOW):
            # Sinon : temps remis à zéro une seconde fois juste après le départ (valeur périmée
            # relue au robot) : même tâche, ses passages restent.
            self.repeats = None
        self._launch_used = True
        self._started_at = now
        self.area_at = None
        self.stall = 0.0
        self._area = None
        self._time = None

    def _observe(self, state: str, attributes: Any) -> None:
        started = attributes.get("started")
        in_task = bool(started) if started is not None else state in IN_TASK
        minutes = _number(attributes.get("cleaning_time"))
        area = _number(attributes.get("cleaned_area"))
        # Nouveau nettoyage : début de tâche, ou temps de nettoyage reparti de zéro en cours de tâche.
        restarted = in_task and minutes is not None and self._time is not None and minutes < self._time
        if (in_task and not self._in_task) or restarted:
            self._new_task(restarted and self._in_task)
        self._in_task = in_task
        if not in_task:
            return
        if minutes is not None:
            self._time = minutes
        if area is not None and minutes is not None and (self._area is None or area > self._area):
            if self._area is not None or area > 0:
                # Période figée close : au-delà de l'écart normal, tout le temps compte. Suivi
                # commencé en cours de tâche (Home Assistant redémarré) : rien à compter avant.
                gap = minutes - (self.area_at if self.area_at is not None else 0)
                if self._area is not None and gap > GRACE_MIN:
                    self.stall += gap - 1
                self.area_at = minutes
            self._area = area


def get_task(hass: HomeAssistant, entry_id: str) -> TaskPasses | None:
    return hass.data.get(DATA_TASKS, {}).get(entry_id)
