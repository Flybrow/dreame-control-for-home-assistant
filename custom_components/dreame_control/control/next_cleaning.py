"""Prochain nettoyage programmé : un capteur horodatage par robot.

Pour tous les utilisateurs, administrateurs ou non : la configuration des automatisations
reste réservée aux administrateurs (comme dans Home Assistant), seul le prochain départ est
publié. Il tient compte des programmations de Home Assistant liées au robot (automatisations
actives qui lancent un nettoyage) et de celles enregistrées dans le robot.

Même calcul que l'Agenda de l'interface (frontend/src/views/automation-agenda.ts et
robot-schedules.ts) : changer les deux ensemble.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from ..const import DOMAIN
from .devices import vacuum_entity_id
from .schedules_api import WEEKDAYS, agenda_view, robot_automations

UNIQUE_PART = "_next_cleaning"
# Recherche du prochain jour : deux semaines (un seul jour choisi, sauté au passage à l'heure
# d'été, renvoie à la semaine suivante).
SEARCH_DAYS = 15
EVENT_AUTOMATION_RELOADED = "automation_reloaded"


def _items(value: Any) -> list[Any]:
    return [] if value is None else value if isinstance(value, list) else [value]


def _hms(value: Any) -> str | None:
    """« 7:30 », « 10:00:00 » → « HH:MM:SS » ; autre chose (entité…) : None."""
    if not isinstance(value, str):
        return None
    parts = value.split(":")
    if len(parts) not in (2, 3) or not all(p.isdigit() for p in parts) or len(parts[0]) > 2:
        return None
    hour, minute, second = (int(p) for p in (parts + ["0"])[:3])
    if hour > 23 or minute > 59 or second > 59 or len(parts[1]) != 2:
        return None
    return f"{hour:02d}:{minute:02d}:{second:02d}"


def _days(value: Any) -> list[int]:
    """Jours d'un déclencheur ou d'une condition (0 = lundi) ; absents : tous."""
    if not _items(value):
        return list(range(7))
    return [WEEKDAYS.index(d) for d in _items(value) if d in WEEKDAYS]


def _in_window(time: str, after: str | None, before: str | None) -> bool:
    if after and before:
        return after <= time < before if after <= before else time >= after or time < before
    if after:
        return time >= after
    return not before or time < before


def next_at(times: list[str], days: list[int], now: datetime, tz: ZoneInfo) -> datetime | None:
    """Prochain instant après `now` où l'horloge du fuseau affiche l'une des heures « HH:MM » un
    des jours `days` (0 = lundi). Heure sautée au passage à l'heure d'été : pas ce jour-là (comme HA)."""
    if not days:
        return None
    # Instants comparés en UTC : deux heures du même fuseau se comparent sinon à l'heure murale,
    # sans tenir compte de l'heure doublée du retour à l'heure d'hiver.
    now = now.astimezone(dt_util.UTC)
    today = now.astimezone(tz).date()
    best: datetime | None = None
    for time in times:
        hour, minute = (int(p) for p in time.split(":")[:2])
        for i in range(SEARCH_DAYS):
            day: date = today + timedelta(days=i)
            wall = datetime(day.year, day.month, day.day, hour, minute)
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


def next_from_view(view: dict[str, Any], now: datetime, tz: ZoneInfo) -> datetime | None:
    """Prochain départ d'une automatisation résumée par `agenda_view` (heures fixes, jours,
    plages horaires) ; None si elle ne part pas d'elle-même à heure fixe."""
    windows = [
        (_days(c.get("weekday")), _hms(c.get("after")), _hms(c.get("before")))
        for c in view.get("conditions", [])
        if c.get("condition") == "time"
    ]
    best: datetime | None = None
    for trigger in view.get("triggers", []):
        times = [t for t in (_hms(a) for a in _items(trigger.get("at"))) if t]
        times = [t for t in times if all(_in_window(t, after, before) for _, after, before in windows)]
        if not times:
            continue
        days = _days(trigger.get("weekday"))
        for window_days, _, _ in windows:
            days = [d for d in days if d in window_days]
        at = next_at([t[:5] for t in times], days, now, tz)
        if at and (best is None or at < best):
            best = at
    return best


def floor_of_view(view: dict[str, Any]) -> int | None:
    """Étage exigé par la condition de carte (« dc:map ») de la programmation, s'il y en a une."""
    for cond in view.get("conditions", []):
        if cond.get("alias") == "dc:map":
            digits = str(cond.get("value_template", "")).rpartition("==")[2].strip()
            return int(digits) if digits.isdigit() else None
    return None


def _robot_days(repeats: Any) -> list[int]:
    """Jours d'une programmation du robot : 7 caractères, dimanche en premier."""
    text = str(repeats or "").rjust(7, "0")[-7:]
    return sorted((i + 6) % 7 for i, c in enumerate(text) if c == "1")


def next_robot(attributes: dict[str, Any], floor: int | None, now: datetime, tz: ZoneInfo) -> datetime | None:
    """Prochain départ des programmations enregistrées dans le robot (attribut « schedule »)."""
    best: datetime | None = None
    for task in _items(attributes.get("schedule")):
        if not isinstance(task, dict) or not task.get("enabled") or task.get("invalid"):
            continue
        time = _hms(task.get("time"))
        if not time:
            continue
        rooms = [r for r in _items(task.get("options")) if str(r).isdigit() and int(r) > 0]
        map_id = int(task["map_id"]) if str(task.get("map_id", "")).isdigit() else 0
        # Pièces d'un autre étage que celui sélectionné : le robot ne part pas.
        if rooms and map_id and floor is not None and map_id != floor:
            continue
        days = list(range(7)) if task.get("once") else _robot_days(task.get("repeats"))
        at = next_at([time[:5]], days, now, tz)
        if at and (best is None or at < best):
            best = at
    return best


def _zone(name: Any, fallback: ZoneInfo) -> ZoneInfo:
    try:
        return ZoneInfo(name) if isinstance(name, str) and name else fallback
    except (ValueError, KeyError, OSError):
        return fallback


def next_cleaning(hass: HomeAssistant, entry_id: str, mac: str, now: datetime) -> tuple[datetime | None, str | None]:
    """Prochain départ (programmations de HA et du robot) et nom de la programmation de HA."""
    tz = _zone(hass.config.time_zone, ZoneInfo("UTC"))
    vacuum = hass.states.get(vacuum_entity_id(hass, entry_id) or "")
    attributes = dict(vacuum.attributes) if vacuum else {}
    selected = attributes.get("selected_map_id")
    floor = int(selected) if str(selected).isdigit() else None
    best: datetime | None = None
    name: str | None = None
    for item in robot_automations(hass, entry_id, mac):
        state = hass.states.get(item["entity_id"])
        if state is None or state.state != "on":
            continue
        view = item.get("agenda") or (agenda_view(item["config"]) if item.get("config") else None)
        if not view:
            continue
        required = floor_of_view(view)
        if required is not None and floor is not None and required != floor:
            continue
        at = next_from_view(view, now, tz)
        if at and (best is None or at < best):
            best, name = at, item["name"]
    robot = next_robot(attributes, floor, now, _zone(attributes.get("timezone"), tz))
    if robot and (best is None or robot < best):
        best, name = robot, None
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
        self._vacuum_key: tuple[Any, ...] | None = None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state, self._watched))
        self.async_on_remove(self.hass.bus.async_listen(EVENT_AUTOMATION_RELOADED, self._on_reload))
        self.async_on_remove(self._cancel_timer)
        self._refresh(write=False)

    @callback
    def _watched(self, data: Any) -> bool:
        entity_id = data.get("entity_id", "")
        return entity_id.startswith("automation.") or entity_id.startswith("vacuum.")

    @callback
    def _on_state(self, event: Event) -> None:
        entity_id = event.data.get("entity_id", "")
        if entity_id.startswith("vacuum."):
            if entity_id != vacuum_entity_id(self.hass, self._entry_id):
                return
            new = event.data.get("new_state")
            attributes = new.attributes if new else {}
            # Seuls l'étage, les programmations du robot et son fuseau changent le résultat.
            key = (attributes.get("selected_map_id"), repr(attributes.get("schedule")), attributes.get("timezone"))
            if key == self._vacuum_key:
                return
            self._vacuum_key = key
        self._refresh()

    @callback
    def _on_reload(self, _event: Event) -> None:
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
        at, name = next_cleaning(self.hass, self._entry_id, self._mac, dt_util.now())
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
