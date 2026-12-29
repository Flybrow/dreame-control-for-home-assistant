"""Chargement, déchargement et arrêt de l'intégration entière, avec un robot simulé."""

import asyncio
import gc
import logging
import threading
import weakref
from unittest.mock import patch

import pytest
from homeassistant.components import persistent_notification
from homeassistant.components.camera import DATA_COMPONENT, async_get_image
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE, STATE_UNAVAILABLE
from homeassistant.setup import async_setup_component
from PIL import Image

from custom_components.dreame_control import coordinator as coordinator_module
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame.exceptions import DeviceException

from .helpers import files_opened
from .simulated_robot import floor, simulated, started


def robot_threads():
    """Fils ouverts par le pilote (minuteurs de l'appareil et de la carte)."""
    return [t.name for t in threading.enumerate() if t.name.startswith("Thread-") and "_run_safe" not in t.name]


def _listening(hass):
    """Écoutes du bus, sauf celles des enregistrements différés de HA, qui vont et viennent."""
    return {event: n for event, n in hass.bus.async_listeners().items() if event != EVENT_HOMEASSISTANT_FINAL_WRITE}


async def _unload(hass, entry):
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


def _asked_again(hass):
    """Reconnexion au compte demandée ?"""
    return [flow["context"]["source"] for flow in hass.config_entries.flow.async_progress()] == [SOURCE_REAUTH]


async def test_unload_leaves_nothing_behind(hass):
    """Rechargé, puis déchargé : ni connexion, ni écoute, ni fil, ni robot gardé en mémoire."""
    with simulated(hass, timers=True) as robots:
        entry = await started(hass)
        assert entry.state is ConfigEntryState.LOADED
        coordinator, device = weakref.ref(entry.runtime_data), weakref.ref(robots[0])
        listeners = entry.runtime_data._listeners
        await _reload(hass, entry)
        assert [robot._protocol.closed for robot in robots] == [1, 0]
        assert not listeners, "écoutes du coordinateur jamais retirées"
        after_one = _listening(hass)
        await _reload(hass, entry)
        assert _listening(hass) == after_one
        await _unload(hass, entry)
        assert [robot._protocol.closed for robot in robots] == [1, 1, 1]
        del robots[:]
        await asyncio.sleep(0.2)
        assert not robot_threads()
        gc.collect()
        assert coordinator() is None and device() is None


async def test_removed_robot_takes_its_notifications_away(hass):
    """Robot supprimé : ses messages quittent la cloche de HA (ils y restaient jusqu'au redémarrage), pas
    ceux d'un autre robot."""
    other = f"{DOMAIN}_AA:BB:CC:DD:EE:02_error_1"
    with simulated(hass):
        entry = await started(hass, notify=["error"])
        persistent_notification.async_create(hass, "Bloqué", notification_id=other)
        entry.runtime_data._create_persistent_notification("Bloqué", "error_1")
        await hass.async_block_till_done()
        assert len(hass.data[persistent_notification.DOMAIN]) == 2
        await _reload(hass, entry)
        assert len(hass.data[persistent_notification.DOMAIN]) == 2
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert list(hass.data[persistent_notification.DOMAIN]) == [other]


async def test_driver_errors_are_still_translated_after_the_unload(hass):
    """Traduction des erreurs du pilote : elle ne dépend pas du dernier robot chargé."""
    hass.config.language = "fr"
    with simulated(hass):
        await _unload(hass, await started(hass))
    assert str(DeviceException(key="device_unavailable")) == "L'appareil n'est pas disponible ou est injoignable"


async def test_changed_language_is_read_once(hass):
    """Langue de HA changée : une seule lecture des textes, pas une par entité (plus de cent)."""
    with simulated(hass):
        entry = await started(hass)
        assert hass.states.get("select.robot_room_1_suction_level").name == "Robot Suction Level Pièce 1"
        read = coordinator_module.json.load
        with (
            patch.dict(coordinator_module._locale_cache),
            patch.object(coordinator_module.json, "load", side_effect=read) as reads,
        ):
            await hass.config.async_update(language="de")
            await hass.async_block_till_done()
            assert reads.call_count == 1
            assert hass.states.get("select.robot_room_1_suction_level").name == "Robot Saugkraft Pièce 1"
        await _unload(hass, entry)


async def test_stop_of_home_assistant_closes_the_connections(hass):
    """Arrêt de HA : robot quitté proprement, sans que ses entités passent par « indisponible » (elles
    l'écriraient dans l'historique à chaque redémarrage)."""
    with simulated(hass) as robots:
        entry = await started(hass)
        before = {state.entity_id: state.state for state in hass.states.async_all()}
        assert STATE_UNAVAILABLE not in before["vacuum.robot"]
        hass.bus.async_fire("homeassistant_stop")
        await hass.async_block_till_done()
        assert robots[0]._protocol.closed == 1
        assert {state.entity_id: state.state for state in hass.states.async_all()} == before
        # Un état écrit pendant l'arrêt trouve encore son robot.
        assert entry.runtime_data.device is robots[0]


async def test_platform_that_fails_leaves_no_connection(hass):
    """Plateforme impossible à charger : le robot est quitté, un nouvel essai n'ouvre pas une connexion
    de plus à côté de la première."""
    with simulated(hass, timers=True) as robots:
        with patch.object(hass.config_entries, "async_forward_entry_setups", side_effect=ImportError("vacuum")):
            entry = await started(hass)
            assert entry.state is ConfigEntryState.SETUP_ERROR
            await _reload(hass, entry)
        assert [robot._protocol.closed for robot in robots] == [1, 1]
        await asyncio.sleep(0.2)
        assert not robot_threads()


async def test_robot_switched_off_at_startup(hass, caplog):
    """HA le dit en une ligne et réessaie : ni trace complète dans le journal, ni connexion oubliée."""
    with simulated(hass, reachable=False) as robots:
        entry = await started(hass)
        assert entry.state is ConfigEntryState.SETUP_RETRY
        assert [robot._protocol.closed for robot in robots] == [1]
        ours = [r for r in caplog.records if "dreame_control" in r.name and r.levelno >= logging.WARNING]
        assert not [r for r in ours if "Traceback" in r.getMessage() or r.exc_info]
        await _unload(hass, entry)


@pytest.mark.parametrize(
    ("prefer_cloud", "reachable", "state"),
    [
        (False, True, ConfigEntryState.LOADED),
        (False, False, ConfigEntryState.SETUP_ERROR),
        (True, True, ConfigEntryState.SETUP_ERROR),
    ],
    ids=["réseau local", "réseau local, robot éteint", "compte seulement"],
)
async def test_account_refused_at_startup(hass, prefer_cloud, reachable, state):
    """Mot de passe changé pendant que HA était arrêté : le robot commandé par le réseau local reste
    utilisable, seul celui qui dépend du compte attend la reconnexion (demandée dans tous les cas)."""
    with (
        simulated(hass, refused=True, dreame_cloud=False, prefer_cloud=prefer_cloud, reachable=reachable),
        patch("homeassistant.config_entries.async_process_deps_reqs"),  # interface absente ici
    ):
        entry = await started(hass)
        assert entry.state is state
        assert _asked_again(hass)
        if state is ConfigEntryState.LOADED:
            assert hass.states.get("vacuum.robot").state != STATE_UNAVAILABLE
            await _unload(hass, entry)


async def test_failed_refresh_keeps_the_robot(hass):
    """« Mettre à jour l'entité » (automatisation) pendant que le robot est hors du Wi-Fi : l'intégration
    s'en remet dès son retour. Elle le quittait pour de bon, toutes ses entités en erreur."""
    await async_setup_component(hass, "homeassistant", {})
    with simulated(hass) as robots:
        entry = await started(hass)
        transport = robots[0]._protocol
        transport.reachable = False
        await hass.services.async_call("homeassistant", "update_entity", {"entity_id": "vacuum.robot"}, blocking=True)
        await hass.async_block_till_done()
        assert transport.closed == 0 and entry.runtime_data.device is robots[0]
        assert not entry.runtime_data.last_update_success
        transport.reachable = True
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert entry.runtime_data.last_update_success
        assert hass.states.get("vacuum.robot").state != STATE_UNAVAILABLE
        await _unload(hass, entry)


async def test_loading_reads_no_file_in_the_event_loop(hass):
    """Chargement complet, relevé compris : aucun fichier lu dans la boucle d'événements."""
    with simulated(hass):
        with files_opened() as opened:
            entry = await started(hass)
        assert entry.state is ConfigEntryState.LOADED
        assert [path for path in opened.loop if DOMAIN in path] == []
        await _unload(hass, entry)


async def test_loading_draws_nothing_in_the_event_loop(hass):
    """Plan, icônes, image d'attente : dessinés pour qui les demande, dans l'exécuteur. L'amont décodait
    les icônes de chaque caméra (une trentaine) dans la boucle d'événements, au chargement."""
    loop, decoded, real = threading.get_ident(), [], Image.open

    def spied(*args, **kwargs):
        decoded.append(threading.get_ident() == loop)
        return real(*args, **kwargs)

    with simulated(hass, model="r2449k", floors=2) as robots, patch.object(Image, "open", spied):
        entry = await started(hass)
        assert decoded == []
        # Un étage de plus : deux caméras de plus.
        maps = robots[0]._map_manager
        maps._saved_map_data[3] = floor(3, 3)
        maps._map_list = [1, 2, 3]
        entry.runtime_data.async_set_updated_data()
        await hass.async_block_till_done()
        assert hass.states.get("camera.robot_map_3") is not None
        assert decoded == []
        image = await async_get_image(hass, "camera.robot_map")
        assert image.content.startswith(b"\x89PNG")
        assert decoded and not any(decoded)
        await _unload(hass, entry)


async def test_map_camera_answers_like_any_camera(hass):
    """Fenêtre de la caméra dans HA : elle demande ses capacités (l'amont ne préparait pas la caméra
    comme HA l'attend ; la réponse était une erreur)."""
    with simulated(hass):
        entry = await started(hass)
        assert hass.data[DATA_COMPONENT].get_entity("camera.robot_map").camera_capabilities.frontend_stream_types == set()
        await _unload(hass, entry)
