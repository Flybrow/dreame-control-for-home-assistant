"""Automatisations de Home Assistant qui font nettoyer le robot : lesquelles, et ce qui est gardé
de leur configuration (heures, jours, plages, étage)."""

from unittest.mock import patch

import pytest

from homeassistant import bootstrap
from homeassistant.helpers import (
    area_registry as ar,
    category_registry as cr,
    device_registry as dr,
    entity_registry as er,
    floor_registry as fr,
    issue_registry as ir,
    label_registry as lr,
    restore_state as rs,
)
from homeassistant.setup import async_setup_component

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import agenda
from custom_components.dreame_control.control.agenda import Agenda, agenda_of

from .ha_tools import MockConfigEntry, with_exclude

MAC = "AA:BB:CC:DD:EE:01"
EVERY_DAY = list(range(7))
AT_10 = [{"trigger": "time", "at": "10:00:00"}]
START = {"action": "vacuum.start", "target": {"entity_id": "vacuum.robot"}}
CLEAN = {"action": "dreame_control.vacuum_clean_segment", "target": {"entity_id": "vacuum.robot"}, "data": {"segments": [1]}}


def _robot(hass, mac=MAC, name="robot"):
    """Robot de Dreame Control : son entrée, son appareil et son aspirateur."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id=mac.lower(), title=name)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, mac)})
    vacuum = er.async_get(hass).async_get_or_create(
        "vacuum", DOMAIN, f"{mac}_{DOMAIN}", config_entry=entry, device_id=device.id, suggested_object_id=name
    )
    return entry, device, vacuum


# Déclencheurs horaires : HA garde leurs minuteries jusqu'à l'arrêt.
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_only_the_automations_that_clean_with_the_robot(hass):
    entry, device, _vacuum = _robot(hass)
    automations = {
        "Matin": {"triggers": AT_10, "actions": [START]},
        # Désigne l'appareil seulement (aucune entité citée), et part sans heure fixe.
        "Par appareil": {
            "triggers": [{"trigger": "event", "event_type": "x"}],
            "actions": [{"action": "vacuum.start", "target": {"device_id": device.id}}],
        },
        # Liée au robot sans le faire nettoyer.
        "Base": {"triggers": AT_10, "actions": [{**START, "action": "vacuum.return_to_base"}]},
        "Lumière": {"triggers": AT_10, "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.couloir"}}]},
    }
    assert await async_setup_component(hass, "automation", {"automation": [{"alias": n, **a} for n, a in automations.items()]})
    await hass.async_block_till_done()
    assert agenda.cleaning_automations(hass, entry.entry_id, MAC) == {
        "automation.matin": Agenda(starts=[(["10:00:00"], EVERY_DAY)]),
        "automation.par_appareil": Agenda(),
    }


async def test_automation_without_entity_is_skipped(hass):
    """Automatisation citée mais absente du composant (en cours de rechargement) : ignorée."""
    entry, _device, _vacuum = _robot(hass)
    with patch.object(agenda, "automations_with_device", return_value=["automation.fantome"]) as cited:
        assert agenda.cleaning_automations(hass, entry.entry_id, MAC) == {}
        cited.assert_called()
        assert await async_setup_component(hass, "automation", {})
        assert agenda.cleaning_automations(hass, entry.entry_id, MAC) == {}


def test_agenda_of_an_automation_completed_in_home_assistant():
    """Configuration réelle : seules les heures, les jours, les plages en clair et l'étage sont
    gardés."""
    raw = {
        "id": "dreame_control_mxcazdzr",
        "alias": "Nettoyage quotidien",
        "triggers": [
            {"trigger": "time", "at": "10:00:00", "weekday": ["mon", "tue", "wed", "thu", "fri"]},
            {"trigger": "time", "at": "input_datetime.reveil"},
            {"trigger": "state", "entity_id": "person.moi"},
        ],
        "conditions": [
            {"alias": "dc:map", "condition": "template", "value_template": "{{ state_attr('vacuum.dreamebot_d10_plus', 'selected_map_id') | int(-1) == 3 }}"},
            {"condition": "cover.shutter_is_open", "target": {"entity_id": "cover.chambre_parental"}, "options": {"for": "00:00:00"}},
            {"condition": "and", "conditions": [{"condition": "time", "after": "input_datetime.debut", "before": "12:00", "weekday": "mon"}]},
            {"condition": "time", "weekday": "tue", "enabled": False},
        ],
        "actions": [
            {"alias": "dc:suction", "action": "select.select_option", "target": {"entity_id": "select.dreame_d10_plus_suction_level"}, "data": {"option": "turbo"}},
            {"choose": [{"conditions": [], "sequence": [{"action": "dreame_control.vacuum_clean_segment", "data": {"segments": [1, 2]}}]}]},
            {"action": "notify.mobile_app_pixel", "data": {"message": "secret"}},
        ],
    }
    assert agenda_of(raw) == Agenda(starts=[(["10:00:00"], [0, 1, 2, 3, 4])], windows=[([0], None, "12:00:00")], floor=3)


@pytest.mark.parametrize(("weekday", "days"), [({}, EVERY_DAY), ({"weekday": []}, []), ({"weekday": "sun"}, [6])], ids=str)
def test_no_day_is_not_every_day(weekday, days):
    """Liste de jours vide : Home Assistant ne lance jamais l'automatisation. Un départ était annoncé."""
    raw = {"triggers": [{**AT_10[0], **weekday}], "conditions": [{"condition": "time", "after": "08:00", **weekday}], "actions": [START]}
    assert agenda_of(raw) == Agenda(starts=[(["10:00:00"], days)], windows=[(days, "08:00:00", None)])


def test_automation_that_does_not_clean_has_no_agenda():
    assert agenda_of({"triggers": AT_10, "actions": [{"action": "notify.notify", "data": {"message": "x"}}]}) is None
    assert agenda_of({"triggers": AT_10, "actions": [{**START, "enabled": False}]}) is None
    assert agenda_of({"triggers": AT_10, "actions": []}) is None
    assert agenda_of({}) is None


def test_former_key_names_are_read():
    """« trigger/condition/action », « platform » et « service » : écriture d'avant HA 2024.10,
    toujours acceptée par Home Assistant."""
    raw = {
        "trigger": {"platform": "time", "at": ["7:30", "19:00:15"]},
        "condition": {"condition": "time", "after": "06:00", "weekday": "sun"},
        "action": {"service": "vacuum.start"},
    }
    assert agenda_of(raw) == Agenda(starts=[(["07:30:00", "19:00:15"], EVERY_DAY)], windows=[([6], "06:00:00", None)])


def test_disabled_trigger_is_not_a_start():
    """Déclencheur désactivé dans l'éditeur de HA : son heure n'est pas un départ."""
    raw = {"triggers": [{"trigger": "time", "at": "06:00:00", "enabled": False}, *AT_10, "illisible"], "actions": [CLEAN]}
    assert agenda_of(raw).starts == [(["10:00:00"], EVERY_DAY)]


def test_shorthand_and_block_counts_like_the_conditions_above():
    """Bloc « and » abrégé (and: [...]) ; condition illisible ignorée."""
    raw = {
        "triggers": [{"trigger": "time", "at": "08:00"}],
        "conditions": ["{{ true }}", {"and": [{"condition": "time", "weekday": ["sat", "sun"], "after": "07:00"}]}],
        "actions": [START],
    }
    assert agenda_of(raw).windows == [([5, 6], "07:00:00", None)]


DEVICE_ACTION = {"domain": "vacuum", "type": "clean", "device_id": "d1", "entity_id": "e1"}


@pytest.mark.parametrize(
    "actions",
    [
        [{"action": "vacuum.clean_area", "target": {"entity_id": "vacuum.robot"}, "data": {"cleaning_area_id": ["cuisine"]}}],
        [DEVICE_ACTION],
        [{"if": [], "then": [CLEAN]}],
        [{"if": [], "then": [], "else": [CLEAN]}],
        [{"choose": [], "default": [CLEAN]}],
        [{"choose": {"conditions": [], "sequence": CLEAN}}],
        [{"sequence": [CLEAN]}],
        [{"parallel": [{"sequence": [CLEAN]}]}],
        [{"repeat": {"count": 2, "sequence": [START]}}],
        [{"parallel": [{"sequence": [{"repeat": {"while": [], "sequence": [START]}}]}]}],
    ],
)
def test_every_way_of_starting_a_cleaning_counts(actions):
    assert agenda_of({"triggers": AT_10, "actions": actions}) == Agenda(starts=[(["10:00:00"], EVERY_DAY)])


@pytest.mark.parametrize(
    "actions", [[{**DEVICE_ACTION, "type": "dock"}], [{"repeat": "x"}], [{"repeat": {"count": 2}}], [{"choose": ["x"]}], ["x"]]
)
def test_dock_and_unreadable_blocks_do_not_clean(actions):
    assert agenda_of({"triggers": AT_10, "actions": actions}) is None


def test_clock_reads_only_plain_times():
    assert agenda.clock("7:30") == "07:30:00"
    assert agenda.clock("10:00:05") == "10:00:05"
    for bad in (None, 730, "abc", "25:00", "10:61", "10:00:61", "1:2", "123:00", "10:00:00:00", "input_datetime.x"):
        assert agenda.clock(bad) is None, bad


@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_automation_of_two_robots_starts_only_the_one_it_aims_at(hass):
    """« Si le robot du bas est rentré, lancer celui du haut » : liée aux deux robots, son départ
    était annoncé pour les deux."""
    robots = {name: _robot(hass, mac, name) for mac, name in (("AA:01", "haut"), ("AA:02", "bas"))}
    for name in robots:
        hass.states.async_set(f"vacuum.{name}", "docked", {})
    _entry, upstairs, vacuum = robots["haut"]
    office = ar.async_get(hass).async_create("Bureau")
    dr.async_get(hass).async_update_device(upstairs.id, area_id=office.id)
    actions = {
        "entite": {"action": "vacuum.start", "target": {"entity_id": "vacuum.haut"}},
        "donnees": {"action": "vacuum.start", "data": {"entity_id": "vacuum.haut"}},
        "appareil": {"action": "vacuum.start", "target": {"device_id": upstairs.id}},
        "piece": {"action": "vacuum.start", "target": {"area_id": office.id}},
        "action_d_appareil": {"domain": "vacuum", "type": "clean", "device_id": upstairs.id, "entity_id": vacuum.id},
        "tous": {"action": "vacuum.start", "target": {"entity_id": "all"}},
        "modele": {"action": "vacuum.start", "target": {"entity_id": "{{ 'vacuum.haut' }}"}},
    }
    docked = [{"condition": "state", "entity_id": f"vacuum.{name}", "state": "docked"} for name in robots]
    automations = [{"alias": n, "triggers": AT_10, "conditions": docked, "actions": [a]} for n, a in actions.items()]
    assert await async_setup_component(hass, "automation", {"automation": automations})
    await hass.async_block_till_done()
    starts = {
        name: {a.removeprefix("automation.") for a in agenda.cleaning_automations(hass, entry.entry_id, mac)}
        for (name, (entry, _device, _vacuum)), mac in zip(robots.items(), ("AA:01", "AA:02"), strict=True)
    }
    # Cible calculée : impossible à lire d'ici, annoncée pour les deux.
    assert starts == {"haut": set(actions), "bas": {"tous", "modele"}}


@with_exclude
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_automation_that_spares_a_robot(hass):
    """« Tous les aspirateurs, sauf celui du bas » : elle était annoncée pour lui aussi."""
    robots = {name: _robot(hass, mac, name) for mac, name in (("AA:01", "haut"), ("AA:02", "bas"))}
    house = ar.async_get(hass).async_create("Maison")
    for _entry, device, _vacuum in robots.values():
        dr.async_get(hass).async_update_device(device.id, area_id=house.id)
    downstairs = robots["bas"][1].id
    targets = {
        "tous": {"entity_id": "all", "exclude": {"entity_id": "vacuum.bas"}},
        "piece": {"area_id": house.id, "exclude": {"device_id": downstairs}},
        "modele": {"area_id": house.id, "exclude": {"entity_id": "{{ 'vacuum.bas' }}"}},
    }
    # Liées aux deux robots par leur condition.
    docked = [{"condition": "state", "entity_id": f"vacuum.{name}", "state": "docked"} for name in robots]
    automations = [
        {"alias": n, "triggers": AT_10, "conditions": docked, "actions": [{"action": "vacuum.start", "target": t}]} for n, t in targets.items()
    ]
    assert await async_setup_component(hass, "automation", {"automation": automations})
    await hass.async_block_till_done()
    starts = {
        name: {a.removeprefix("automation.") for a in agenda.cleaning_automations(hass, entry.entry_id, mac)}
        for (name, (entry, _device, _vacuum)), mac in zip(robots.items(), ("AA:01", "AA:02"), strict=True)
    }
    # Exception calculée : impossible à lire d'ici, annoncée pour les deux.
    assert starts == {"haut": set(targets), "bas": {"modele"}}


# --- Appareil partagé avec une autre intégration, avant HA 2026.8 ------------------------------

SHARED_ID = "appareil_d_avant_2026_8"
STAMP = "2025-01-01T00:00:00+00:00"
SHARED_DEVICE = {
    "area_id": None,
    "config_entries": ["nous", "routeur"],
    "config_entries_subentries": {"nous": [None], "routeur": [None]},
    "configuration_url": None,
    "connections": [["mac", MAC.lower()]],
    "created_at": STAMP,
    "disabled_by": None,
    "entry_type": None,
    "hw_version": None,
    "id": SHARED_ID,
    "identifiers": [[DOMAIN, MAC]],
    "labels": [],
    "manufacturer": "Dreame",
    "model": "D10 Plus",
    "model_id": None,
    "modified_at": STAMP,
    "name": "D10 Plus",
    "name_by_user": None,
    "primary_config_entry": "nous",
    "serial_number": None,
    "sw_version": None,
    "via_device_id": None,
}


@pytest.mark.parametrize("load_registries", [False])
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_automation_by_the_id_of_a_formerly_shared_device(hass, hass_storage):
    """Un traceur de routeur se rattachait à l'appareil du robot par son adresse MAC. HA 2026.8 a
    coupé cet appareil en un par intégration (nouveaux identifiants) et suit encore l'ancien, que
    les automatisations ont gardé : elles partent, mais n'étaient annoncées nulle part."""
    hass_storage[dr.STORAGE_KEY] = {
        "version": 1,
        "minor_version": 12,
        "key": dr.STORAGE_KEY,
        "data": {"devices": [SHARED_DEVICE], "deleted_devices": []},
    }
    for domain, entry_id in ((DOMAIN, "nous"), ("unifi", "routeur")):
        MockConfigEntry(domain=domain, entry_id=entry_id, unique_id=MAC.lower(), title=domain).add_to_hass(hass)
    dr.async_setup(hass)
    for module in (ar, cr, dr, er, fr, ir, lr, rs):
        await module.async_load(hass)
    hass.data[bootstrap.DATA_REGISTRIES_LOADED] = None
    [ours] = dr.async_entries_for_config_entry(dr.async_get(hass), "nous")
    assert ours.id != SHARED_ID  # coupé en deux par HA
    er.async_get(hass).async_get_or_create(
        "vacuum", DOMAIN, f"{MAC}_{DOMAIN}", config_entry=hass.config_entries.async_get_entry("nous"), device_id=ours.id
    )
    by_device = {"alias": "Matin", "triggers": AT_10, "actions": [{"action": "vacuum.start", "target": {"device_id": SHARED_ID}}]}
    assert await async_setup_component(hass, "automation", {"automation": [by_device]})
    await hass.async_block_till_done()
    assert list(agenda.cleaning_automations(hass, "nous", MAC)) == ["automation.matin"]
