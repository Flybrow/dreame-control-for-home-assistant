"""Vues HTTP de la carte : connexion exigée, adresses à nous, images seulement."""

from collections import deque
from functools import partial
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from aiohttp.web import HTTPNotFound
from homeassistant.components.camera import CameraView

from custom_components.dreame_control import camera
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame.types import RecoveryMapInfo

from .ha_tools import MockConfigEntry
from .simulated_robot import simulated, started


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
    with patch.object(hass, "http", SimpleNamespace(register_view=views.append)):
        for _robot in range(2):
            await camera.async_setup_entry(hass, entry, lambda *_: None)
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


@pytest.mark.parametrize(("index", "name"), [("2", "map2-2024-12-28_03-46"), ("3", "map2-3")])
async def test_recovery_file_is_named_after_its_floor_and_date(hass, index, name):
    """Lien « fichier » des attributs de la caméra (sauvegarde de la carte). Le nom du fichier chez Dreame, donné
    jusqu'ici à qui voit la caméra, porte les identifiants du compte et du robot. Sans date : son numéro."""
    asked = []
    with simulated(hass, floors=2) as made:
        await started(hass)
        maps = made[0]._map_manager
        maps._saved_map_data[2].recovery_map_list = [
            RecoveryMapInfo(2, time, None, f"c-123/r-456/{number}", f"c-123/r-456/{number}.mb.tbz2", 1)
            for number, time in enumerate((1735300000, 1735386400, None), 1)
        ]
        maps._protocol.cloud.get_file = lambda url: b"archive of " + url.encode()
        maps._get_file_url = lambda name, _interim: asked.append(name) or name[-9:]
        entity = hass.data["camera"].get_entity("camera.robot_map_2")
        request = SimpleNamespace(query={"index": index, "file": "1"})
        response = await camera.CameraRecoveryView(None).handle(request, entity)
    assert asked == [f"c-123/r-456/{index}.mb.tbz2"]
    assert (response.body, response.content_type) == (f"archive of {index}.mb.tbz2".encode(), "application/x-tar+gzip")
    assert response.headers["Content-Disposition"] == f"attachment; filename={name}.mb.tbz2"


@pytest.mark.parametrize("index", ["abc", "0", "-1", "²", "1.0", "", "9" * 5000])
@pytest.mark.parametrize(
    ("view", "query"), [("CameraHistoryView", {}), ("CameraRecoveryView", {}), ("CameraRecoveryView", {"file": "1"})]
)
async def test_unreadable_number_is_a_page_that_does_not_exist(index, view, query):
    """Numéro illisible dans l'adresse : page introuvable, et non une erreur 500 avec sa trace. « 0 » donnait la plus
    ancienne version."""
    request = SimpleNamespace(query={**query, "index": index})
    with pytest.raises(HTTPNotFound):
        await getattr(camera, view).serve(None, request, SimpleNamespace(map_index=0, history_map_image=None))


@pytest.mark.parametrize(
    ("asked", "drawn"),
    [
        (None, None),
        ("#f00", (255, 0, 0, 255)),
        ("#00ff0080", (0, 255, 0, 128)),
        ("rgb(1, 2, 3)", (1, 2, 3, 255)),
        ("red", (255, 0, 0, 255)),
        *((wrong, None) for wrong in ("#zzz", "#12", "rgb(a,b,c)", "rgba(1,2,3,x)", "bleu", "#" * 500)),
    ],
)
async def test_box_of_an_obstacle_photo_in_the_color_asked(hass, asked, drawn):
    """Couleur donnée dans l'adresse. Illisible, elle faisait échouer la page (erreur 500 et trace dans le journal)."""
    colors = []

    async def picture(_data, _obstacle, _box, _crop, color, _key):
        colors.append(color)
        return b"jpg"

    async def found(_func, _index):
        return b"photo", SimpleNamespace(object_name="user/3.jpg")

    entity = SimpleNamespace(
        map_index=0, device=SimpleNamespace(obstacle_image=None), _try_call=found, _get_proxy_obstacle_image=picture
    )
    entity.obstacle_image = partial(camera.DreameVacuumCameraEntity.obstacle_image, entity)
    query = {"index": "3"} | ({"color": asked} if asked else {})
    response = await camera.CameraObstacleView.serve(None, SimpleNamespace(query=query), entity)
    assert (response.body, colors) == (b"jpg", [drawn])
