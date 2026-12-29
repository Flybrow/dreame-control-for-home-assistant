"""Prochain nettoyage programmé : un capteur horodatage par robot.

Pour tous les utilisateurs, administrateurs ou non : la configuration des automatisations
reste réservée aux administrateurs (comme dans Home Assistant), seul le prochain départ est
publié. Il tient compte des programmations de Home Assistant liées au robot (automatisations
actives qui lancent un nettoyage, control/agenda.py) et de celles enregistrées dans le robot.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import TrackStates, async_track_point_in_utc_time, async_track_state_change_filtered
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from .agenda import Agenda, cleaning_automations, clock, items
from .devices import vacuum_entity_id

UNIQUE_PART = "_next_cleaning"
# Recherche du prochain jour : deux semaines (un seul jour choisi, sauté au passage à l'heure
# d'été, renvoie à la semaine suivante).
SEARCH_DAYS = 15
EVENT_AUTOMATION_RELOADED = "automation_reloaded"


def _in_window(time: str, after: str | None, before: str | None) -> bool:
    """Même règle que la condition horaire de HA : fin avant le début, ou égale, la plage passe
    minuit (« avant 00:00 » seul : toute la journée)."""
    start, end = after or "00:00:00", before or "24:00:00"
    return start <= time < end if start < end else not end <= time < start


def next_at(times: list[str], days: list[int], now: datetime, tz: tzinfo) -> datetime | None:
    """Prochain instant après `now` où l'horloge du fuseau affiche l'une des heures « HH:MM:SS » un
    des jours `days` (0 = lundi). Heure sautée au passage à l'heure d'été : pas ce jour-là (comme HA)."""
    if not days:
        return None
    # Instants comparés en UTC : deux heures du même fuseau se comparent sinon à l'heure murale,
    # sans tenir compte de l'heure doublée du retour à l'heure d'hiver.
    now = now.astimezone(dt_util.UTC)
    today = now.astimezone(tz).date()
    best: datetime | None = None
    for time in times:
        hour, minute, second = (int(p) for p in time.split(":"))
        for i in range(SEARCH_DAYS):
            day: date = today + timedelta(days=i)
            wall = datetime(day.year, day.month, day.day, hour, minute, second)
            if wall.replace(tzinfo=tz).astimezone(dt_util.UTC).astimezone(tz).replace(tzinfo=None) != wall:
                continue
            # Heure doublée au retour à l'heure d'hiver : HA part aux deux (fold 0 puis 1).
            after = [
                at
                for fold in (0, 1)
                if (at := wall.replace(tzinfo=tz, fold=fold).astimezone(dt_util.UTC)) > now
            ]
            if after and wall.weekday() in days:
                if best is None or min(after) < best:
                    best = min(after)
                break
    return best


def next_from_agenda(agenda: Agenda, now: datetime, tz: tzinfo) -> datetime | None:
    """Prochain départ d'une automatisation ; None si elle ne part pas d'elle-même à heure fixe."""
    best: datetime | None = None
    for times, days in agenda.starts:
        times = [t for t in times if all(_in_window(t, after, before) for _, after, before in agenda.windows)]
        days = [d for d in days if all(d in window_days for window_days, _, _ in agenda.windows)]
        at = next_at(times, days, now, tz)
        if at and (best is None or at < best):
            best = at
    return best


def _robot_days(repeats: Any) -> list[int]:
    """Jours d'une programmation du robot : 7 caractères, dimanche en premier."""
    text = str(repeats or "").rjust(7, "0")[-7:]
    return sorted((i + 6) % 7 for i, c in enumerate(text) if c == "1")


def robot_view(attributes: Any) -> dict[str, Any]:
    """Ce que le prochain départ lit de l'aspirateur : étage sélectionné, programmations du robot
    et fuseau. L'attribut « schedule » contient les objets du pilote (`ScheduledTask`), convertis
    en texte seulement vers le navigateur : ici, en dictionnaires."""
    tasks = [task.as_dict() if hasattr(task, "as_dict") else task for task in items(attributes.get("schedule"))]
    return {"selected_map_id": attributes.get("selected_map_id"), "schedule": tasks, "timezone": attributes.get("timezone")}


def next_robot(robot: dict[str, Any], floor: int | None, now: datetime, tz: tzinfo) -> datetime | None:
    """Prochain départ des programmations enregistrées dans le robot (voir `robot_view`)."""
    best: datetime | None = None
    for task in items(robot.get("schedule")):
        if not isinstance(task, dict) or not task.get("enabled") or task.get("invalid"):
            continue
        time = clock(task.get("time"))
        if not time:
            continue
        rooms = [r for r in items(task.get("options")) if str(r).isdigit() and int(r) > 0]
        map_id = int(task["map_id"]) if str(task.get("map_id", "")).isdigit() else 0
        # Pièces d'un autre étage que celui sélectionné : le robot ne part pas.
        if rooms and map_id and floor is not None and map_id != floor:
            continue
        days = list(range(7)) if task.get("once") else _robot_days(task.get("repeats"))
        at = next_at([time], days, now, tz)
        if at and (best is None or at < best):
            best = at
    return best


async def async_zone(name: Any) -> tzinfo | None:
    """Fuseau annoncé par le robot ; None s'il est inconnu. Un fuseau pas encore connu est lu sur
    le disque : par la fonction de Home Assistant, hors de la boucle d'événements."""
    if not isinstance(name, str) or not name:
        return None
    try:
        return await dt_util.async_get_time_zone(name)
    except (ValueError, OSError):  # nom mal formé (« ../x »), dossier (« Europe »)
        return None


def next_cleaning(
    hass: HomeAssistant, entry_id: str, mac: str, now: datetime, robot: dict[str, Any], robot_tz: tzinfo | None = None
) -> tuple[datetime | None, str | None]:
    """Prochain départ (programmations de HA et du robot) et nom de la programmation de HA.
    `robot_tz` : fuseau du robot (voir `async_zone`) ; None : celui de Home Assistant."""
    tz = dt_util.get_default_time_zone()
    selected = robot.get("selected_map_id")
    floor = int(selected) if str(selected).isdigit() else None
    best: datetime | None = None
    name: str | None = None
    for entity_id, agenda in cleaning_automations(hass, entry_id, mac).items():
        state = hass.states.get(entity_id)
        if state is None or state.state != "on":
            continue
        if agenda.floor is not None and floor is not None and agenda.floor != floor:
            continue
        at = next_from_agenda(agenda, now, tz)
        if at and (best is None or at < best):
            best, name = at, state.name
    at = next_robot(robot, floor, now, robot_tz or tz)
    if at and (best is None or at < best):
        best, name = at, None
    return best, name


class NextCleaningSensor(SensorEntity):
    """Prochain nettoyage programmé (programmations de Home Assistant et du robot)."""

    _attr_has_entity_name = True
    _attr_translation_key = "next_cleaning"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:calendar-clock"
    _attr_should_poll = False

    def __init__(self, entry_id: str, mac: str) -> None:
        self._entry_id = entry_id
        self._mac = mac
        self._attr_unique_id = f"{mac}{UNIQUE_PART}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, mac)})
        self._timer: CALLBACK_TYPE | None = None
        # Dernier étage et dernières programmations connus du robot (voir `robot_view`).
        self._robot: dict[str, Any] = {}
        # Fuseau du robot et le nom auquel il correspond : relu seulement quand ce nom change.
        self._robot_tz: tzinfo | None = None
        self._robot_tz_name: Any = None
        self._tz_task: asyncio.Task[None] | None = None

    async def async_added_to_hass(self) -> None:
        watched = TrackStates(False, set(), {"automation", "vacuum"})
        self.async_on_remove(async_track_state_change_filtered(self.hass, watched, self._on_state).async_remove)
        self.async_on_remove(self.hass.bus.async_listen(EVENT_AUTOMATION_RELOADED, self._on_change))
        # Fuseau de Home Assistant changé : ses programmations partent à une autre heure (sauf la
        # prochaine : HA garde la minuterie déjà armée).
        self.async_on_remove(self.hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, self._on_change))
        self.async_on_remove(self._cancel_timer)
        self.async_on_remove(self._cancel_tz_task)
        self._read_robot()
        await self._async_read_tz()
        self._refresh(write=False)

    @callback
    def _read_robot(self) -> bool:
        """Relit l'étage, les programmations du robot et son fuseau ; vrai s'ils ont changé.
        Robot injoignable : ses attributs manquent, les derniers connus restent (sans étage, le
        départ d'un autre étage serait annoncé)."""
        vacuum = self.hass.states.get(vacuum_entity_id(self.hass, self._entry_id) or "")
        if vacuum is None or vacuum.state == STATE_UNAVAILABLE:
            return False
        robot = robot_view(vacuum.attributes)
        changed = robot != self._robot
        self._robot = robot
        return changed

    async def _async_read_tz(self) -> None:
        """Fuseau du robot, s'il en annonce un autre que celui déjà lu (et encore un autre pendant
        la lecture : le dernier l'emporte)."""
        while (name := self._robot.get("timezone")) != self._robot_tz_name:
            self._robot_tz, self._robot_tz_name = await async_zone(name), name

    async def _async_change_tz(self) -> None:
        await self._async_read_tz()
        self._refresh()

    @callback
    def _cancel_tz_task(self) -> None:
        if self._tz_task:
            self._tz_task.cancel()
            self._tz_task = None

    @callback
    def _on_state(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        if entity_id.startswith("vacuum."):
            if entity_id != vacuum_entity_id(self.hass, self._entry_id) or not self._read_robot():
                return
            if self._robot.get("timezone") != self._robot_tz_name:
                self._cancel_tz_task()
                self._tz_task = self.hass.async_create_task(self._async_change_tz(), f"{DOMAIN} robot time zone")
                return
        else:
            old, new = event.data["old_state"], event.data["new_state"]
            if old and new and (old.state, old.name) == (new.state, new.name):
                return  # simple déclenchement (deux changements d'attributs chacun)
        self._refresh()

    @callback
    def _on_change(self, _event: Event) -> None:
        self._refresh()

    @callback
    def _cancel_timer(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None

    @callback
    def _on_time(self, _now: datetime) -> None:
        self._timer = None
        self._refresh()

    @callback
    def _refresh(self, write: bool = True) -> None:
        at, name = next_cleaning(self.hass, self._entry_id, self._mac, dt_util.now(), self._robot, self._robot_tz)
        self._attr_native_value = at
        self._attr_extra_state_attributes = {"schedule": name} if name else {}
        self._cancel_timer()
        if at is not None:
            # Départ passé : le suivant (une seconde après, l'heure est dépassée ; jamais dans le
            # passé, qui relancerait aussitôt le calcul).
            when = max(at, dt_util.utcnow()) + timedelta(seconds=1)
            self._timer = async_track_point_in_utc_time(self.hass, self._on_time, when)
        if write:
            self.async_write_ha_state()


async def async_setup_next_cleaning_sensor(hass: HomeAssistant, entry: ConfigEntry, coordinator, async_add_entities) -> None:
    async_add_entities([NextCleaningSensor(entry.entry_id, coordinator.device.mac)])
