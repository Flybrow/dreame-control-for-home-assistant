"""Vues HTTP de la carte : connexion exigée, adresses à nous, images seulement."""

from collections import deque
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from aiohttp.web import HTTPNotFound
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
    entry.runtime_data = SimpleNamespace(device=device, async_add_listener=lambda *_: lambda: None)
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
    assert len(views) == len({view.url for view in views}) == 4


@pytest.mark.parametrize("view", ["CameraObstacleView", "CameraHistoryView", "CameraRecoveryView", "CameraWifiView"])
async def test_camera_of_another_integration_is_not_found(view):
    with pytest.raises(HTTPNotFound):
        await getattr(camera, view)(None).handle(SimpleNamespace(query={}), SimpleNamespace(entity_id="camera.entree"))


def test_map_links_expire_like_those_of_any_camera():
    """Lien ouvert sans connexion (plan, historique, photos d'obstacles) : HA renouvelle le jeton
    toutes les 5 min et garde le précédent. Un lien copié ne vaut donc plus rien après 10 min."""
    entity = object.__new__(camera.DreameVacuumCameraEntity)
    entity.access_tokens = deque(maxlen=2)
    entity.async_update_token()
    copied = entity.access_tokens[-1]
    entity.async_update_token()
    assert copied in entity.access_tokens
    entity.async_update_token()
    assert copied not in entity.access_tokens


@pytest.mark.parametrize(
    ("view", "method"),
    [("CameraHistoryView", "history_map_image"), ("CameraRecoveryView", "recovery_map"), ("CameraWifiView", "wifi_map_data")],
)
async def test_past_maps_are_images_kept_by_the_browser_only(view, method):
    """Nettoyage passé, version de récupération, carte Wi-Fi : une image, jamais les données
    brutes de la carte (demandées par la seule Dreame Vacuum Card), ni gardée par un cache partagé."""
    asked = []

    async def answer(*args):
        asked.append(args)
        return b"png"

    request = SimpleNamespace(query={"data": "1", "resources": "1"})
    response = await getattr(camera, view).serve(None, request, SimpleNamespace(map_index=0, **{method: answer}))
    assert (response.body, response.content_type) == (b"png", "image/png")
    assert "Content-Encoding" not in response.headers
    assert response.headers.get("Cache-Control", "private").startswith("private")
    assert len(asked) == 1


async def test_past_map_that_no_longer_exists_is_not_found():
    async def answer(*_args):
        return None

    for view, method in (("CameraHistoryView", "history_map_image"), ("CameraRecoveryView", "recovery_map"), ("CameraWifiView", "wifi_map_data")):
        with pytest.raises(HTTPNotFound):
            await getattr(camera, view).serve(None, SimpleNamespace(query={}), SimpleNamespace(map_index=0, **{method: answer}))


async def test_recovery_file_is_downloaded_under_its_name():
    """Lien « fichier » des attributs de la caméra (sauvegarde de la carte)."""

    async def answer(index):
        return b"archive", "https://files.example/x", f"user/{index}.mb.tbz2"

    request = SimpleNamespace(query={"index": "2", "file": "1"})
    response = await camera.CameraRecoveryView.serve(None, request, SimpleNamespace(recovery_map_file=answer))
    assert (response.body, response.content_type) == (b"archive", "application/x-tar+gzip")
    assert response.headers["Content-Disposition"] == "attachment; filename=user-2.mb.tbz2"
