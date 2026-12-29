"""Erreurs que le pilote avalait sans un mot (code amont patché par la synchro) : elles se lisent au journal, et ce
qui suit continue comme avant."""

import logging
import queue
import threading
from types import SimpleNamespace

import pytest

from custom_components.dreame_control.dreame.device import GoToZoneSettings
from custom_components.dreame_control.dreame.protocol import DreameVacuumDreameHomeCloudProtocol
from custom_components.dreame_control.dreame.types import RestartableTimer

from .simulated_robot import simulated, started


def _written(caplog, level):
    return [r.getMessage() for r in caplog.records if r.levelno == level and r.name.startswith("custom_components.dreame_")]


def test_failing_timer_is_reported_and_still_runs(caplog):
    """Relevés périodiques du robot et de la carte : une erreur imprévue les arrêtait sans une ligne."""
    timer, failed, done = RestartableTimer(), threading.Event(), threading.Event()

    def unforeseen():
        failed.set()
        raise TypeError("défaut du code")

    timer.start(0, unforeseen)
    assert failed.wait(5)
    timer.start(0, done.set)
    assert done.wait(5)
    timer.stop()
    [message] = _written(caplog, logging.WARNING)
    assert "unforeseen" in message and "défaut du code" in caplog.text


@pytest.mark.parametrize(("already_seen", "level"), [(True, logging.WARNING), (False, logging.DEBUG)])
async def test_unreadable_map_is_reported(hass, caplog, already_seen, level):
    """Carte d'un format inconnu : tant qu'aucune n'avait été lue, rien ne le disait, même en débogage."""
    with simulated(hass) as made:
        await started(hass)
        maps = made[0]._map_manager
        maps._available, maps._need_new_map = already_seen, True

        def unreadable():
            raise TypeError("format inconnu")

        maps.request_new_map = unreadable
        caplog.set_level(logging.DEBUG)
        caplog.clear()
        await hass.async_add_executor_job(maps.update)
        assert any("Map update" in message for message in _written(caplog, level))
        assert "format inconnu" in caplog.text


async def test_settings_not_given_back_after_a_point_are_reported(hass, caplog):
    """« Aller à » : le robot part avec d'autres réglages, puis reprend les siens. S'il les refuse, il garde ceux du
    trajet : c'est dit."""
    with simulated(hass) as made:
        await started(hass)
        device = made[0]
        device.status.go_to_zone = GoToZoneSettings(x=100, y=100, suction_level=3)
        device._protocol.answer = 80001
        caplog.clear()
        await hass.async_add_executor_job(device._restore_go_to_zone)
        assert device.status.go_to_zone is None
        assert any("Settings" in message for message in _written(caplog, logging.WARNING))


def test_message_that_is_not_understood_is_reported_without_its_content(caplog):
    """Message du serveur illisible : sa nature seulement (il porte le Wi-Fi, les fichiers de la carte)."""
    account = SimpleNamespace(
        _client_connected=True, _connected=True, _message_callback=print, _connected_callback=None, _client_queue=queue.Queue()
    )
    caplog.set_level(logging.DEBUG)
    message = SimpleNamespace(payload=b'{"ssid": "Freebox-1234')
    DreameVacuumDreameHomeCloudProtocol._on_client_message(None, account, message)
    assert account._client_queue.empty()
    assert len(_written(caplog, logging.DEBUG)) == 1
    assert "Freebox" not in caplog.text
