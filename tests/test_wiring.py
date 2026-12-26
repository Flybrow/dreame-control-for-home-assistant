"""Mise en place réelle (robot et plateformes factices) : ce que le code prépare est bien branché.

test_contract.py lit le texte des sources : une commande peut y être écrite sans être inscrite
dans Home Assistant. Ici, les vraies fonctions de `__init__.py` et `control/__init__.py` tournent."""

import importlib
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

import custom_components.dreame_control as integration
from custom_components.dreame_control import control
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control.local_map import get_local_map
from custom_components.dreame_control.control.log_redact import LOGGERS, RedactSignedUrls
from custom_components.dreame_control.control.notifier import EVENT_TASK
from custom_components.dreame_control.control.robot_ops import edit_lock
from custom_components.dreame_control.control.task_passes import get_task

from .test_contract import COMMAND_LITERAL, _frontend_text

MAC = "AA:BB:CC:DD:EE:01"


async def _setup_control(hass):
    """Vraie mise en place ; seul le panneau (bundle, frontend) est remplacé."""
    with patch.object(control, "async_setup_panel", AsyncMock()), patch.object(control, "async_show_panel", AsyncMock()):
        assert await integration.async_setup(hass, {})


async def test_every_command_used_by_the_interface_is_registered(hass):
    await _setup_control(hass)
    registered = set(hass.data["websocket_api"])
    used = {f"{DOMAIN}/{name}" for name in COMMAND_LITERAL.findall(_frontend_text())}
    assert used and used <= registered, sorted(used - registered)
    # Action propre à Dreame Control (zones nommées : Planning, phrases Assist, boutons).
    assert hass.services.has_service(DOMAIN, "vacuum_clean_named_zone")


# Commandes permises à tous les utilisateurs (lecture seule). Une commande nouvelle doit être rangée
# ici ou dans ADMIN_COMMANDS : oubliée, elle serait ouverte à tous sans que rien ne le dise.
OPEN_COMMANDS = {
    "devices",
    "error",
    "history/list",
    "local_map/subscribe",
    "map/history",
    "map/native/subscribe",
    "map/recovery",
    "map/subscribe",
    "map/wifi",
    "maps/list",
}
ADMIN_COMMANDS = {
    "history/import",
    "history/restore",
    "local_map/background",
    "local_map/zones",
    "map/temporary",
    "map_objects/save",
    "maps/action",
    "migration/plan",
    "migration/run",
    "restrictions/save",
    "robot_schedule/delete",
    "robot_schedule/save",
    "robot_schedule/toggle",
    "rooms/edit",
    "rooms/settings",
    "schedules/list",
    "settings/get",
    "settings/set",
}


async def test_every_command_is_open_or_admin_on_purpose(hass):
    await _setup_control(hass)
    handlers = {
        name.removeprefix(f"{DOMAIN}/"): handler
        for name, (handler, _schema) in hass.data["websocket_api"].items()
        if name.startswith(f"{DOMAIN}/")
    }
    assert set(handlers) == OPEN_COMMANDS | ADMIN_COMMANDS
    member = SimpleNamespace(user=SimpleNamespace(is_admin=False))
    for name in sorted(ADMIN_COMMANDS):
        # Refus avant toute lecture du message : aucun paramètre à fournir.
        with pytest.raises(Unauthorized):
            handlers[name](hass, member, {"id": 1, "type": f"{DOMAIN}/{name}"})


async def test_signed_urls_are_redacted_once_set_up(hass):
    loggers = [logging.getLogger(name) for name in LOGGERS]
    # Filtres posés par un autre test (journaux communs à toute la session) : retirés d'abord.
    for logger in loggers:
        logger.filters[:] = [f for f in logger.filters if not isinstance(f, RedactSignedUrls)]
    await _setup_control(hass)
    for logger in loggers:
        assert any(isinstance(f, RedactSignedUrls) for f in logger.filters), logger.name


@pytest.fixture
async def robot(hass, hass_storage):
    """Robot mis en place par le vrai `async_setup_entry` : téléphone choisi pour les alertes."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="D10 Plus")
    entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create("vacuum", DOMAIN, f"{MAC}_{DOMAIN}", config_entry=entry, suggested_object_id="robot")
    hass_storage[f"{DOMAIN}.settings.{entry.entry_id}"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.settings.{entry.entry_id}",
        "data": {"settings": {"notify_targets": ["mobile_app_phone"]}, "notified": []},
    }
    device = SimpleNamespace(mac=MAC, listen=Mock(), listen_error=Mock(), disconnect=Mock())
    coordinator = SimpleNamespace(
        device=device,
        _device=device,
        _unsub_dispatcher=None,
        async_config_entry_first_refresh=AsyncMock(),
        async_add_listener=lambda _cb, *_: lambda: None,
    )
    with (
        patch.object(integration, "DreameVacuumDataUpdateCoordinator", return_value=coordinator),
        patch.object(hass.config_entries, "async_forward_entry_setups", AsyncMock()),
        patch.object(hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)),
        patch.object(control, "async_hide_panel"),
    ):
        assert await integration.async_setup_entry(hass, entry)
        yield entry


async def test_finished_cleaning_reaches_the_phone_until_unloaded(hass, robot):
    """Notifications réellement démarrées avec l'appareil, arrêtées avec lui."""
    notify = async_mock_service(hass, "notify", "mobile_app_phone")
    done = {"entity_id": "vacuum.robot", "completed": True, "cleaned_area": 42, "cleaning_time": 30}
    hass.bus.async_fire(EVENT_TASK, done)
    await hass.async_block_till_done()
    assert len(notify) == 1
    assert await integration.async_unload_entry(hass, robot)
    hass.bus.async_fire(EVENT_TASK, {**done, "cleaned_area": 12})
    await hass.async_block_till_done()
    assert len(notify) == 1


async def test_running_cleaning_is_followed_from_the_setup(hass, robot):
    """Passages : suivi réellement démarré avec l'appareil (progression de l'interface)."""
    hass.states.async_set("vacuum.robot", "cleaning", {"started": True, "cleaning_time": 0, "cleaned_area": 0})
    await hass.async_block_till_done()
    assert get_task(hass, robot.entry_id).as_dict() is not None


async def test_unload_forgets_the_edit_lock_and_reloads_open_maps(hass, robot):
    """Rechargement pendant une modification de carte : l'ancien verrou n'est pas repris (il
    bloquerait toute modification), les cartes ouvertes sont prévenues."""
    lock = edit_lock(hass, robot.entry_id)
    await lock.acquire()
    reloaded = []
    hass.data.setdefault(control.DATA_STREAMS, {})[robot.entry_id] = {lambda: reloaded.append(True)}
    assert await integration.async_unload_entry(hass, robot)
    assert edit_lock(hass, robot.entry_id) is not lock
    assert reloaded == [True]


async def test_removed_robot_forgets_its_files(hass, hass_storage, robot):
    assert await integration.async_unload_entry(hass, robot)
    await integration.async_remove_entry(hass, robot)
    assert not [key for key in hass_storage if key.endswith(robot.entry_id)]


@pytest.mark.parametrize(
    ("platform", "descriptions", "translation_key", "unique_id"),
    [
        ("sensor", "SENSORS", "next_cleaning", f"{MAC}_next_cleaning"),
        ("button", "BUTTONS", "cleaning_zone", f"{MAC}_cleaning_zone_a1b2c3"),
    ],
)
async def test_platforms_add_our_entities(hass, platform, descriptions, translation_key, unique_id):
    """Capteur « Prochain nettoyage » et boutons des zones nommées : ajoutés par la vraie mise en
    place des plateformes amont (leurs propres entités, elles, sont mises de côté)."""
    module = importlib.import_module(f"custom_components.dreame_control.{platform}")
    entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower())
    entry.add_to_hass(hass)
    device = SimpleNamespace(mac=MAC, capability=SimpleNamespace(shortcuts=False), status=SimpleNamespace(selected_map=None))
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = SimpleNamespace(device=device)
    zone = {"id": "a1b2c3", "name": "Canapé", "x": 0, "y": 0, "width": 900, "height": 900, "angle": 0, "show_name": False}
    await get_local_map(hass, entry.entry_id).async_set_zones(3, [zone])
    registry = er.async_get(hass)
    known = registry.async_get_or_create(platform, DOMAIN, unique_id, config_entry=entry, translation_key=translation_key)
    added = []
    with patch.object(module, descriptions, ()):
        await module.async_setup_entry(hass, entry, lambda entities, *_: added.extend(entities))
    assert [entity.unique_id for entity in added] == [unique_id]
    # Déjà connue de HA (renommée, rangée dans une pièce) : le ménage amont du registre la garde.
    assert registry.async_get(known.entity_id) is not None
