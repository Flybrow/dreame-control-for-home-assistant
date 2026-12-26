"""Vues HTTP de la carte : connexion exigée, adresses à nous, compression hors de la boucle de HA."""

import gzip
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from homeassistant.components.camera import CameraView
from homeassistant.helpers import entity_platform
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dreame_control import camera
from custom_components.dreame_control.const import DOMAIN


async def test_every_map_view_needs_a_login_and_our_own_address(hass):
    """Vues HTTP réellement inscrites par la caméra : toutes derrière une connexion (ou le jeton
    vérifié par CameraView.get de HA), toutes à notre adresse (coexistence avec Dreame Vacuum),
    une seule fois pour deux robots. Une vue ajoutée par l'amont est vérifiée comme les autres."""
    views = []
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    device = SimpleNamespace(capability=SimpleNamespace(map=True), status=SimpleNamespace(map_list=None))
    hass.data[DOMAIN] = {entry.entry_id: SimpleNamespace(device=device, async_add_listener=lambda *_: None)}
    hass.data["camera"] = SimpleNamespace()
    token = entity_platform.current_platform.set(Mock())
    try:
        with patch.object(hass, "http", SimpleNamespace(register_view=views.append)):
            for _robot in range(2):
                await camera.async_setup_entry(hass, entry, lambda *_: None)
    finally:
        entity_platform.current_platform.reset(token)
    protected = [view for view in views if view.requires_auth or getattr(type(view), "get", None) is CameraView.get]
    assert [view.url for view in views if view not in protected] == []
    assert [view.url for view in views if not view.url.startswith(f"/api/{DOMAIN}/")] == []
    assert len(views) == len({view.url for view in views}) == 6


@pytest.mark.parametrize(("view", "method"), [("CameraHistoryView", "history_map_image"), ("CameraRecoveryView", "recovery_map")])
async def test_past_maps_are_compressed_off_the_event_loop(hass, view, method):
    """Carte d'un nettoyage passé ou version de récupération (plus de 1 Mo) : compressée hors de la
    boucle de HA, comme la carte Wi-Fi (seule vue vérifiée par test_coordinator_patch.py)."""
    loop_thread, threads, compress = threading.get_ident(), [], gzip.compress

    async def answer(*_args):
        return '{"map": 1}'

    def spy(data, *args, **kwargs):
        threads.append(threading.get_ident())
        return compress(data, *args, **kwargs)

    with patch.object(camera.gzip, "compress", spy):
        response = await getattr(camera, view).handle(None, SimpleNamespace(query={"data": "1"}), SimpleNamespace(hass=hass, map_index=0, **{method: answer}))
    assert gzip.decompress(response.body) == b'{"map": 1}'
    assert threads and loop_thread not in threads
