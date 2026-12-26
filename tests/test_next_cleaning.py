"""Prochain nettoyage programmé : calcul (comme l'Agenda de l'interface) et capteur."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockEntityPlatform

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import next_cleaning as nc
from custom_components.dreame_control.control.schedules_api import agenda_view

PARIS = ZoneInfo("Europe/Paris")
MAC = "AA:BB:CC:DD:EE:01"


def utc(*args) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def test_next_at_like_home_assistant():
    monday = utc(2026, 3, 2, 8, 0)  # 09:00 à Paris
    assert nc.next_at(["10:00"], list(range(7)), monday, PARIS) == utc(2026, 3, 2, 9, 0)
    assert nc.next_at(["08:00"], list(range(7)), monday, PARIS) == utc(2026, 3, 3, 7, 0)
    # Mercredi seulement.
    assert nc.next_at(["10:00"], [2], monday, PARIS) == utc(2026, 3, 4, 9, 0)
    assert nc.next_at(["10:00"], [], monday, PARIS) is None
    # Passage à l'heure d'été (29 mars 2026) : 02:30 n'existe pas ce jour-là, pas de départ.
    saturday = utc(2026, 3, 28, 12, 0)
    assert nc.next_at(["02:30"], list(range(7)), saturday, PARIS) == utc(2026, 3, 30, 0, 30)
    assert nc.next_at(["02:30"], [6], saturday, PARIS) == utc(2026, 4, 5, 0, 30)
    # Dimanche 10:00 en heure d'été (UTC+2).
    assert nc.next_at(["10:00"], [6], saturday, PARIS) == utc(2026, 3, 29, 8, 0)
    # Retour à l'heure d'hiver (25 octobre 2026) : pendant la seconde 02:30 (00:30 UTC), 02:45 de
    # la première occurrence est déjà passée ; la seconde 02:45 (01:45 UTC) l'est pas.
    second = datetime(2026, 10, 25, 2, 30, tzinfo=PARIS, fold=1)
    assert second.astimezone(timezone.utc) == utc(2026, 10, 25, 1, 30)
    assert nc.next_at(["02:45"], list(range(7)), second, PARIS) == utc(2026, 10, 25, 1, 45)
    # Pendant la première 02:30 (00:30 UTC) : la première 02:45 (00:45 UTC), comme HA.
    first = datetime(2026, 10, 25, 2, 30, tzinfo=PARIS, fold=0)
    assert nc.next_at(["02:45"], list(range(7)), first, PARIS) == utc(2026, 10, 25, 0, 45)


def test_next_from_view_days_and_time_windows():
    monday = utc(2026, 3, 2, 8, 0)
    view = {
        "triggers": [{"trigger": "time", "at": ["10:00:00", "22:00:00"]}],
        "conditions": [{"condition": "time", "after": "08:00:00", "before": "20:00:00", "weekday": ["wed", "fri"]}],
        "actions": [{"action": "vacuum.start"}],
    }
    # 22:00 hors de la plage ; lundi et mardi exclus par les jours.
    assert nc.next_from_view(view, monday, PARIS) == utc(2026, 3, 4, 9, 0)
    # Jours du déclencheur et de la condition croisés : aucun commun.
    view["triggers"][0]["weekday"] = ["mon"]
    assert nc.next_from_view(view, monday, PARIS) is None
    # Plage qui passe minuit.
    night = {"triggers": [{"trigger": "time", "at": ["23:30:00", "12:00:00"]}], "conditions": [{"condition": "time", "after": "22:00", "before": "06:00"}]}
    assert nc.next_from_view(night, monday, PARIS) == utc(2026, 3, 2, 22, 30)
    assert nc.next_from_view({"triggers": [], "conditions": []}, monday, PARIS) is None


def test_floor_of_view():
    assert nc.floor_of_view({"conditions": [{"alias": "dc:map", "value_template": "== 3"}]}) == 3
    assert nc.floor_of_view({"conditions": [{"condition": "time"}]}) is None


def test_next_robot_schedules():
    monday = utc(2026, 3, 2, 8, 0)
    # Jours du robot : 7 caractères, dimanche en premier (« 0100000 » = lundi).
    monday_task = {"enabled": True, "time": "10:00", "repeats": "0100000", "map_id": 0, "options": []}
    assert nc.next_robot({"schedule": [monday_task]}, None, monday, PARIS) == utc(2026, 3, 2, 9, 0)
    # Désactivée, invalide : ignorées.
    assert nc.next_robot({"schedule": [{**monday_task, "enabled": False}]}, None, monday, PARIS) is None
    assert nc.next_robot({"schedule": [{**monday_task, "invalid": True}]}, None, monday, PARIS) is None
    # Une seule fois : le prochain 08:30 (demain).
    once = {"enabled": True, "time": "08:30", "once": True, "repeats": "0000000"}
    assert nc.next_robot({"schedule": [once]}, None, monday, PARIS) == utc(2026, 3, 3, 7, 30)
    # Pièces d'un autre étage que celui sélectionné : le robot ne part pas.
    rooms = {**monday_task, "map_id": 4, "options": [1, 2]}
    assert nc.next_robot({"schedule": [rooms]}, 3, monday, PARIS) is None
    assert nc.next_robot({"schedule": [rooms]}, 4, monday, PARIS) == utc(2026, 3, 2, 9, 0)
    assert nc.next_robot({}, None, monday, PARIS) is None


async def _setup(hass):
    await hass.config.async_set_time_zone("Europe/Paris")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="Robot")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, MAC)})
    er.async_get(hass).async_get_or_create("vacuum", DOMAIN, f"{MAC}_{DOMAIN}", config_entry=entry, device_id=device.id, suggested_object_id="robot")
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 3, "schedule": []})
    floor3 = {
        "id": "dc_1",
        "alias": "Matin",
        "triggers": [{"trigger": "time", "at": "10:00:00"}],
        "conditions": [{"alias": "dc:map", "condition": "template", "value_template": "{{ state_attr('vacuum.robot', 'selected_map_id') | int(-1) == 3 }}"}],
        "actions": [{"action": "dreame_control.vacuum_clean_segment", "target": {"entity_id": "vacuum.robot"}, "data": {"segments": [1]}, "alias": "dc:clean"}],
    }
    floor4 = {**floor3, "id": "dc_2", "alias": "Étage", "triggers": [{"trigger": "time", "at": "09:30:00"}]}
    floor4["conditions"] = [{**floor3["conditions"][0], "value_template": floor3["conditions"][0]["value_template"].replace("== 3", "== 4")}]
    unrelated = {"id": "other", "alias": "Lumière", "triggers": [{"trigger": "time", "at": "06:00:00"}], "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.x"}}]}
    # Liée au robot mais ne lance pas de nettoyage (retour à la base) : pas un départ.
    dock = {"id": "dock", "alias": "Base", "triggers": [{"trigger": "time", "at": "05:00:00"}], "actions": [{"action": "vacuum.return_to_base", "target": {"entity_id": "vacuum.robot"}}]}
    assert await async_setup_component(hass, "automation", {"automation": [floor3, floor4, unrelated, dock]})
    await hass.async_block_till_done()
    return entry


# Déclencheurs horaires des automatisations : HA garde leurs minuteries jusqu'à l'arrêt.
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_follows_schedules_floor_and_robot(hass, freezer):
    freezer.move_to("2026-03-02 08:00:00+00:00")  # lundi 09:00 à Paris
    entry = await _setup(hass)
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    await hass.async_block_till_done()
    state = hass.states.get(sensor.entity_id)
    # Étage 3 sélectionné : « Étage » (étage 4, 09:30) ne part pas ; « Matin » à 10:00 ; la
    # lumière ne nettoie pas.
    assert state.state == "2026-03-02T09:00:00+00:00"
    assert state.attributes["schedule"] == "Matin"
    assert state.attributes["device_class"] == "timestamp"
    # Étage 4 sélectionné sur le robot : « Étage » à 09:30.
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 4, "schedule": []})
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T08:30:00+00:00"
    # Programmation du robot plus tôt (09:15) : c'est elle, sans nom de programmation de HA.
    task = {"enabled": True, "time": "09:15", "repeats": "1111111", "map_id": 0, "options": []}
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 4, "schedule": [task]})
    await hass.async_block_till_done()
    state = hass.states.get(sensor.entity_id)
    assert state.state == "2026-03-02T08:15:00+00:00"
    assert "schedule" not in state.attributes
    # Automatisation désactivée : plus prise en compte.
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 4, "schedule": []})
    await hass.services.async_call("automation", "turn_off", {"entity_id": "automation.etage"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "unknown"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_running_an_automation_recomputes_nothing(hass, freezer):
    # Chaque départ d'une automatisation change deux fois ses attributs : avec 200 automatisations,
    # 6 ms de boucle à chaque départ de n'importe laquelle.
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    await hass.async_block_till_done()
    hass.services.async_register("light", "turn_on", lambda _call: None)
    with patch.object(nc, "next_cleaning", wraps=nc.next_cleaning) as compute:
        await hass.services.async_call("automation", "trigger", {"entity_id": "automation.lumiere"}, blocking=True)
        await hass.async_block_till_done()
        assert hass.states.get("automation.lumiere").attributes["last_triggered"]
        compute.assert_not_called()
        # Renommée ou désactivée : recalculé.
        matin = hass.states.get("automation.matin")
        hass.states.async_set("automation.matin", "on", {**matin.attributes, "friendly_name": "Lundi"})
        await hass.async_block_till_done()
        assert compute.call_count == 1
        await hass.services.async_call("automation", "turn_off", {"entity_id": "automation.matin"}, blocking=True)
        await hass.async_block_till_done()
        assert compute.call_count >= 2
    assert hass.states.get(sensor.entity_id).state == "unknown"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_moves_to_the_next_run_once_passed(hass, freezer):
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"
    freezer.move_to("2026-03-02 09:00:02+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T09:00:00+00:00"


def test_unknown_time_zone_falls_back():
    assert nc._zone("Nowhere/Nope", PARIS) is PARIS
    assert nc._zone(None, PARIS) is PARIS
    assert nc._zone("Europe/Paris", ZoneInfo("UTC")) == PARIS



def test_clock_and_window_helpers():
    assert nc._hms("7:30") == "07:30:00"
    assert nc._hms("10:00:05") == "10:00:05"
    for bad in (None, 730, "abc", "25:00", "10:61", "10:00:61", "1:2", "123:00", "10:00:00:00"):
        assert nc._hms(bad) is None, bad
    assert nc._in_window("10:00:00", None, "12:00:00")
    assert not nc._in_window("13:00:00", None, "12:00:00")
    assert nc._in_window("13:00:00", "12:00:00", None)
    assert not nc._in_window("11:00:00", "12:00:00", None)
    assert nc._in_window("03:00:00", None, None)
    # Comme HA : fin égale au début (« avant 00:00 » seul compris), la plage dure toute la journée.
    for time in ("00:00:00", "01:00:00", "10:00:00", "23:59:59"):
        assert nc._in_window(time, None, "00:00:00"), time
        assert nc._in_window(time, "10:00:00", "10:00:00"), time
    # Heure non écrite en clair (entité) : ignorée.
    view = {"triggers": [{"trigger": "time", "at": ["input_datetime.x"]}], "conditions": []}
    assert nc.next_from_view(view, utc(2026, 3, 2, 8, 0), PARIS) is None


def test_robot_schedule_ignores_unreadable_entries():
    monday = utc(2026, 3, 2, 8, 0)
    tasks = ["texte", {"enabled": True, "time": "nope", "repeats": "1111111"}, {"enabled": True, "time": "10:00", "repeats": "1111111", "map_id": "x"}]
    assert nc.next_robot({"schedule": tasks}, 3, monday, PARIS) == utc(2026, 3, 2, 9, 0)


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_setup_reload_and_other_robots(hass, freezer):
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    added = []
    coordinator = SimpleNamespace(device=SimpleNamespace(mac=MAC))
    await nc.async_setup_next_cleaning_sensor(hass, entry, coordinator, added.extend)
    sensor = added[0]
    assert sensor.unique_id == f"{MAC}_next_cleaning"
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    await hass.async_block_till_done()
    refreshes = []
    real = sensor._refresh
    sensor._refresh = lambda write=True: (refreshes.append(write), real(write))
    # Autre aspirateur : ignoré. Même étage / programmations / fuseau : rien à recalculer.
    hass.states.async_set("vacuum.autre", "cleaning", {"selected_map_id": 9})
    hass.states.async_set("vacuum.robot", "cleaning", {"selected_map_id": 3, "schedule": []})
    await hass.async_block_till_done()
    count = len(refreshes)
    hass.states.async_set("vacuum.robot", "returning", {"selected_map_id": 3, "schedule": []})
    await hass.async_block_till_done()
    assert len(refreshes) == count
    # Automatisations rechargées : recalcul ; heure du départ passée (minuterie) : recalcul.
    hass.bus.async_fire("automation_reloaded")
    await hass.async_block_till_done()
    assert len(refreshes) == count + 1
    sensor._on_time(utc(2026, 3, 2, 9, 0, 1))
    assert len(refreshes) == count + 2
    # Aspirateur retiré (intégration rechargée) : dernier étage connu gardé, aucune erreur.
    hass.states.async_remove("vacuum.robot")
    hass.bus.async_fire("automation_reloaded")
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_reads_the_schedules_of_the_driver(hass, freezer):
    """L'aspirateur publie les programmations du robot sous forme d'objets du pilote (convertis
    en texte vers le navigateur seulement) : le capteur les ignorait toutes."""
    from custom_components.dreame_control.dreame.device import DreameVacuumDevice
    from custom_components.dreame_control.dreame.types import DreameVacuumProperty, ScheduledTask

    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    robot = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    robot.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
    robot._handle_properties([{"did": str(DreameVacuumProperty.SCHEDULE.value), "code": 0, "value": "1-1-09:15-1111111-1-0-1-2-0;2-0-09:05-1111111-1-0-1-2-0"}])
    tasks = robot.status.schedule
    assert [type(task) for task in tasks] == [ScheduledTask, ScheduledTask]
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 3, "schedule": tasks, "timezone": "Europe/Paris"})
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T08:15:00+00:00"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_keeps_the_floor_of_an_unreachable_robot(hass, freezer):
    """Robot injoignable : ses attributs manquent. Sans étage connu, le capteur annonçait le
    départ d'une programmation d'un autre étage (« Étage », 09:30), qui ne part pas."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    await MockEntityPlatform(hass, domain="sensor").async_add_entities([sensor])
    hass.states.async_set("vacuum.robot", "unavailable", {})
    hass.bus.async_fire("automation_reloaded")
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"
    # De retour sur l'autre étage : recalcul.
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 4, "schedule": []})
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T08:30:00+00:00"


CLEAN = [{"action": "dreame_control.vacuum_clean_segment", "target": {"entity_id": "vacuum.robot"}, "data": {"segments": [1]}}]


def test_disabled_trigger_is_not_announced():
    """Déclencheur désactivé dans l'éditeur de HA : son heure n'est pas un départ."""
    raw = {
        "triggers": [{"trigger": "time", "at": "06:00:00", "enabled": False}, {"trigger": "time", "at": "10:00:00"}],
        "actions": CLEAN,
    }
    assert agenda_view(raw)["triggers"] == [{"trigger": "time", "at": ["10:00:00"]}]


@pytest.mark.parametrize(
    "block",
    [
        {"if": [], "then": CLEAN},
        {"if": [], "then": [], "else": CLEAN},
        {"choose": [], "default": CLEAN},
        {"sequence": CLEAN},
        {"parallel": [{"sequence": CLEAN}]},
    ],
)
def test_cleaning_inside_a_block_is_announced(block):
    """Nettoyage lancé dans un « si », une séquence ou en parallèle : l'automatisation nettoie."""
    view = agenda_view({"triggers": [{"trigger": "time", "at": "10:00:00"}], "actions": [block]})
    assert view is not None and view["actions"] == [{"action": "dreame_control.vacuum_clean_segment"}]


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_robot_schedules_are_read_in_the_time_zone_of_the_robot(hass):
    """Robot réglé sur un autre fuseau que Home Assistant : ses programmations suivent le sien."""
    entry = await _setup(hass)
    task = {"enabled": True, "time": "10:00", "repeats": "1111111", "map_id": 0, "options": []}
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 9, "schedule": [task], "timezone": "America/New_York"})
    robot = nc.robot_view(hass.states.get("vacuum.robot").attributes)
    at, name = nc.next_cleaning(hass, entry.entry_id, MAC, utc(2026, 3, 2, 8, 0), robot)
    assert (at, name) == (utc(2026, 3, 2, 15, 0), None)
