"""Prochain nettoyage programmé : calcul et capteur."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import next_cleaning as nc
from custom_components.dreame_control.control.agenda import Agenda

from .ha_tools import MockConfigEntry, MockEntityPlatform
from .helpers import files_opened

PARIS = ZoneInfo("Europe/Paris")
MAC = "AA:BB:CC:DD:EE:01"


def utc(*args) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def test_next_at_like_home_assistant():
    monday = utc(2026, 3, 2, 8, 0)  # 09:00 à Paris
    assert nc.next_at(["10:00:00"], list(range(7)), monday, PARIS) == utc(2026, 3, 2, 9, 0)
    assert nc.next_at(["08:00:00"], list(range(7)), monday, PARIS) == utc(2026, 3, 3, 7, 0)
    # À la seconde près, comme HA.
    assert nc.next_at(["09:00:00", "09:00:30"], list(range(7)), monday, PARIS) == utc(2026, 3, 2, 8, 0, 30)
    # Mercredi seulement.
    assert nc.next_at(["10:00:00"], [2], monday, PARIS) == utc(2026, 3, 4, 9, 0)
    assert nc.next_at(["10:00:00"], [], monday, PARIS) is None
    # Passage à l'heure d'été (29 mars 2026) : 02:30 n'existe pas ce jour-là, pas de départ.
    saturday = utc(2026, 3, 28, 12, 0)
    assert nc.next_at(["02:30:00"], list(range(7)), saturday, PARIS) == utc(2026, 3, 30, 0, 30)
    assert nc.next_at(["02:30:00"], [6], saturday, PARIS) == utc(2026, 4, 5, 0, 30)
    # Dimanche 10:00 en heure d'été (UTC+2).
    assert nc.next_at(["10:00:00"], [6], saturday, PARIS) == utc(2026, 3, 29, 8, 0)
    # Retour à l'heure d'hiver (25 octobre 2026) : pendant la seconde 02:30 (00:30 UTC), 02:45 de
    # la première occurrence est déjà passée ; la seconde 02:45 (01:45 UTC) l'est pas.
    second = datetime(2026, 10, 25, 2, 30, tzinfo=PARIS, fold=1)
    assert second.astimezone(timezone.utc) == utc(2026, 10, 25, 1, 30)
    assert nc.next_at(["02:45:00"], list(range(7)), second, PARIS) == utc(2026, 10, 25, 1, 45)
    # Pendant la première 02:30 (00:30 UTC) : la première 02:45 (00:45 UTC), comme HA.
    first = datetime(2026, 10, 25, 2, 30, tzinfo=PARIS, fold=0)
    assert nc.next_at(["02:45:00"], list(range(7)), first, PARIS) == utc(2026, 10, 25, 0, 45)


def test_next_from_agenda_days_and_time_windows():
    monday = utc(2026, 3, 2, 8, 0)
    window = ([2, 4], "08:00:00", "20:00:00")  # mercredi et vendredi
    # 22:00 hors de la plage ; lundi et mardi exclus par les jours.
    agenda = Agenda(starts=[(["10:00:00", "22:00:00"], list(range(7)))], windows=[window])
    assert nc.next_from_agenda(agenda, monday, PARIS) == utc(2026, 3, 4, 9, 0)
    # Jours du déclencheur et de la condition croisés : aucun commun.
    assert nc.next_from_agenda(Agenda(starts=[(["10:00:00"], [0])], windows=[window]), monday, PARIS) is None
    # Plage qui passe minuit.
    night = Agenda(starts=[(["23:30:00", "12:00:00"], list(range(7)))], windows=[(list(range(7)), "22:00:00", "06:00:00")])
    assert nc.next_from_agenda(night, monday, PARIS) == utc(2026, 3, 2, 22, 30)
    # Plusieurs déclencheurs : le premier à partir.
    two = Agenda(starts=[(["12:00:00"], [0]), (["09:15:00"], [0])])
    assert nc.next_from_agenda(two, monday, PARIS) == utc(2026, 3, 2, 8, 15)
    assert nc.next_from_agenda(Agenda(), monday, PARIS) is None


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


async def _sensor(hass, entry):
    sensor = nc.NextCleaningSensor(entry.entry_id, MAC)
    platform = MockEntityPlatform(hass, domain="sensor")
    platform.config_entry = entry
    await platform.async_add_entities([sensor])
    await hass.async_block_till_done()
    return sensor


# Déclencheurs horaires des automatisations : HA garde leurs minuteries jusqu'à l'arrêt.
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_follows_schedules_floor_and_robot(hass, freezer):
    freezer.move_to("2026-03-02 08:00:00+00:00")  # lundi 09:00 à Paris
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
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
    sensor = await _sensor(hass, entry)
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
    from tests.ha_tools import async_fire_time_changed

    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"
    freezer.move_to("2026-03-02 09:00:02+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T09:00:00+00:00"


def _robot_at_ten(hass, zone, state="docked"):
    """Robot sur un étage sans programmation de HA, avec une programmation à lui : 10:00, tous
    les jours, à l'heure de `zone`."""
    task = {"enabled": True, "time": "10:00", "repeats": "1111111", "map_id": 0, "options": []}
    hass.states.async_set("vacuum.robot", state, {"selected_map_id": 9, "schedule": [task], "timezone": zone})


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_time_zones_are_never_read_in_the_event_loop(hass, freezer):
    """Un fuseau pas encore connu est lu sur le disque : jamais dans la boucle d'événements, ni
    pour Home Assistant (UTC compris), ni pour le robot."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    ZoneInfo.clear_cache()
    with files_opened() as opened:
        sensor = await _sensor(hass, entry)
        _robot_at_ten(hass, "America/New_York")
        await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T15:00:00+00:00"
    assert opened.loop == []
    assert any("New_York" in path for path in opened.workers)


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_time_zone_of_the_robot_is_looked_up_when_its_name_changes(hass, freezer):
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    with patch.object(nc.dt_util, "async_get_time_zone", wraps=nc.dt_util.async_get_time_zone) as lookup:
        for state in ("docked", "cleaning", "returning"):
            _robot_at_ten(hass, "America/New_York", state)
            await hass.async_block_till_done()
        assert [call.args for call in lookup.call_args_list] == [("America/New_York",)]
        _robot_at_ten(hass, "Asia/Tokyo")
        await hass.async_block_till_done()
        assert [call.args for call in lookup.call_args_list] == [("America/New_York",), ("Asia/Tokyo",)]
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T01:00:00+00:00"


@pytest.mark.parametrize("zone", ["Nowhere/Nope", "../etc/passwd", "Europe", "", None, 42, ["Asia/Tokyo"]])
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_unknown_time_zone_of_the_robot_falls_back_to_home_assistant(hass, freezer, caplog, zone):
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    _robot_at_ten(hass, "Asia/Tokyo")
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T01:00:00+00:00"
    _robot_at_ten(hass, zone)
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"  # 10:00 à Paris
    assert "Traceback" not in caplog.text


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_last_time_zone_of_the_robot_wins(hass, freezer):
    """Nom changé pendant la lecture du précédent : le dernier annoncé l'emporte, dans tous les
    ordres de réponse."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    real, slow = nc.dt_util.async_get_time_zone, asyncio.Event()

    async def lookup(name):
        if name == "America/New_York":
            await slow.wait()
        return await real(name)

    with patch.object(nc.dt_util, "async_get_time_zone", side_effect=lookup):
        _robot_at_ten(hass, "America/New_York")
        await asyncio.sleep(0)
        _robot_at_ten(hass, "Asia/Tokyo")
        await asyncio.sleep(0)
        slow.set()
        await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T01:00:00+00:00"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_time_zone_changed_while_the_sensor_is_added(hass, freezer):
    """Même chose au chargement : la première lecture, plus lente que la suivante, finit après elle."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    _robot_at_ten(hass, "America/New_York")
    real = nc.dt_util.async_get_time_zone
    asked, slow, read = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def lookup(name):
        if name == "America/New_York":
            asked.set()
            await slow.wait()
        zone = await real(name)
        if name == "Asia/Tokyo":
            asyncio.get_running_loop().call_soon(read.set)  # une fois le capteur servi
        return zone

    with patch.object(nc.dt_util, "async_get_time_zone", side_effect=lookup):
        adding = hass.async_create_task(_sensor(hass, entry))
        await asked.wait()
        _robot_at_ten(hass, "Asia/Tokyo")
        await read.wait()
        slow.set()
        sensor = await adding
    assert hass.states.get(sensor.entity_id).state == "2026-03-03T01:00:00+00:00"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_sensor_removed_while_a_time_zone_is_read(hass, freezer):
    """Intégration rechargée pendant la lecture : ni minuterie ni état laissés derrière."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    slow = asyncio.Event()

    async def lookup(_name):
        await slow.wait()
        return PARIS

    with patch.object(nc.dt_util, "async_get_time_zone", side_effect=lookup):
        _robot_at_ten(hass, "America/New_York")
        await asyncio.sleep(0)
        await sensor.async_remove()
        slow.set()
        await hass.async_block_till_done()
    assert sensor._timer is None
    assert hass.states.get(sensor.entity_id).state == "unavailable"


def test_time_window_like_home_assistant():
    assert nc._in_window("10:00:00", None, "12:00:00")
    assert not nc._in_window("13:00:00", None, "12:00:00")
    assert nc._in_window("13:00:00", "12:00:00", None)
    assert not nc._in_window("11:00:00", "12:00:00", None)
    assert nc._in_window("03:00:00", None, None)
    # Fin égale au début (« avant 00:00 » seul compris) : la plage dure toute la journée.
    for time in ("00:00:00", "01:00:00", "10:00:00", "23:59:59"):
        assert nc._in_window(time, None, "00:00:00"), time
        assert nc._in_window(time, "10:00:00", "10:00:00"), time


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


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_time_zone_of_home_assistant_changed(hass, freezer):
    """Fuseau changé dans les réglages de HA : ses programmations partent à une autre heure, l'heure
    annoncée restait l'ancienne jusqu'au changement suivant."""
    freezer.move_to("2026-03-02 08:00:00+00:00")
    entry = await _setup(hass)
    sensor = await _sensor(hass, entry)
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T09:00:00+00:00"
    await hass.config.async_update(time_zone="Europe/Lisbon")
    await hass.async_block_till_done()
    assert hass.states.get(sensor.entity_id).state == "2026-03-02T10:00:00+00:00"


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_robot_schedules_are_read_in_the_time_zone_of_the_robot(hass):
    """Robot réglé sur un autre fuseau que Home Assistant : ses programmations suivent le sien."""
    entry = await _setup(hass)
    task = {"enabled": True, "time": "10:00", "repeats": "1111111", "map_id": 0, "options": []}
    hass.states.async_set("vacuum.robot", "docked", {"selected_map_id": 9, "schedule": [task], "timezone": "America/New_York"})
    robot = nc.robot_view(hass.states.get("vacuum.robot").attributes)
    monday = utc(2026, 3, 2, 8, 0)
    assert nc.next_cleaning(hass, entry.entry_id, MAC, monday, robot, ZoneInfo("America/New_York")) == (utc(2026, 3, 2, 15, 0), None)
    # Fuseau du robot inconnu : celui de Home Assistant (Paris).
    assert nc.next_cleaning(hass, entry.entry_id, MAC, monday, robot) == (utc(2026, 3, 2, 9, 0), None)
