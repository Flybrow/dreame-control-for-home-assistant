"""Robot déconnecté (code amont patché par la synchro) : déchargement pendant une reconnexion, image."""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from miio.exceptions import DeviceError, DeviceException as MiioException
from miio.miioprotocol import MiIOProtocol

from custom_components.dreame_control.camera import DreameVacuumCameraEntity
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.exceptions import CommandFailedException, DeviceException
from custom_components.dreame_control.dreame.map import DreameVacuumMapDataJsonRenderer
from custom_components.dreame_control.dreame.protocol import DreameVacuumProtocol


@pytest.mark.parametrize("account", ["dreame", "mi"])
def test_integration_unloaded_during_a_reconnection_leaves_nothing_open(account):
    # Avant : le client MQTT ouvert après le déchargement restait connecté jusqu'au redémarrage.
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    opened = []

    class Protocol(MagicMock):
        def connect(self, *_):
            device.disconnect()  # l'utilisateur recharge l'intégration à cet instant
            opened.append("client")
            return {"model": "dreame.vacuum.r2205", "fw_ver": "1", "mac": "AA:BB:CC:DD:EE:FF"}

        def disconnect(self):
            opened.clear()

    device._protocol = Protocol(dreame_cloud=account == "dreame", cloud=None)
    device._request_properties = MagicMock()
    device.connect_device()
    assert not opened
    device._request_properties.assert_not_called()


@pytest.mark.parametrize(
    ("failure", "kind", "key", "said"),
    [
        (MiioException("No response from the device"), DeviceException, "device_unavailable", "No response"),
        (MiioException(), DeviceException, "device_unavailable", "no answer"),
        (DeviceError({"code": -9999, "message": "user ack timeout"}), CommandFailedException, "command_failed", "-9999"),
    ],
    ids=["unanswered", "network down", "refused"],
)
def test_robot_reached_directly_fails_like_the_others(failure, kind, key, said):
    """Robot Xiaomi commandé sur le réseau local, sans réponse : l'erreur de python-miio passait telle quelle, et
    l'action de Home Assistant finissait en « erreur inconnue »."""
    robot = DreameVacuumProtocol("192.0.2.10", "0" * 32)
    with patch.object(MiIOProtocol, "send", side_effect=failure), pytest.raises(kind) as raised:
        robot.set_property(4, 4, 1)
    assert raised.value.translation_key == key and said in str(raised.value)


class Camera(DreameVacuumCameraEntity):
    """Caméra de la carte, sans Home Assistant autour (seules ses images comptent ici)."""

    def __init__(self, executor):  # super().__init__ non appelé : il lui faut toute l'intégration
        self._renderer = MagicMock(render_complete=True, disconnected_map_image=b"floue", default_map_image=b"vide")
        self._proxy_renderer = None
        self.map_index = 0
        self._should_poll = True
        self._last_map_request = 0
        self._image, self._default_map = b"carte", False
        self._last_updated = self._last_rendered = 5
        self._frame_id = 5
        self._render_task = None
        self.coordinator = SimpleNamespace(hass=SimpleNamespace(async_add_executor_job=executor), device=MagicMock())
        self.online = False

    frame_interval = 0
    status = SimpleNamespace(located=True, active=False, robot_status=0, station_status=0)
    device = property(
        lambda self: SimpleNamespace(cloud_connected=self.online, update_map=lambda: None, status=self.status)
    )
    _map_data = property(lambda self: SimpleNamespace(last_updated=5, timestamp_ms=5000, frame_id=5))


async def test_disconnected_image_is_drawn_outside_the_event_loop():
    in_executor = []

    async def executor(job, *args):
        in_executor.append(True)
        try:
            return job(*args)
        finally:
            in_executor.pop()

    camera = Camera(executor)
    drawn = []
    type(camera._renderer).disconnected_map_image = property(
        lambda _: drawn.append("exécuteur" if in_executor else "boucle") or b"floue"
    )
    camera.update()  # coupure : personne ne regarde, rien à dessiner
    assert drawn == []
    assert await camera.async_camera_image() == b"floue"
    assert await camera.async_camera_image() == b"floue"  # une seule fois
    assert drawn == ["exécuteur"]


async def test_map_back_during_the_drawing_is_not_replaced():
    async def executor(job, *args):
        image = job(*args)
        camera._image = b"nouvelle carte"  # le robot est revenu pendant ce calcul
        await asyncio.sleep(0)
        return image

    camera = Camera(executor)
    assert await camera.async_camera_image() == b"nouvelle carte"


async def test_two_requests_when_the_map_comes_back_both_get_it():
    # Deux écrans ouverts : pendant le dessin demandé par le premier, le second recevait une
    # réponse vide (erreur 500, image cassée dans le tableau de bord).
    async def executor(job, *args):
        return job(*args)

    async def draw(last_updated):
        await asyncio.sleep(0)
        camera._image, camera._last_rendered = b"nouvelle carte", last_updated

    camera = Camera(executor)
    camera.coordinator.hass.async_create_task = asyncio.ensure_future
    camera._render_frame = draw
    camera.update()  # coupure : personne ne demande d'image pendant ce temps
    camera.online = True
    camera.update()
    images = await asyncio.gather(camera.async_camera_image(), camera.async_camera_image())
    assert images == [b"nouvelle carte"] * 2


async def test_robot_never_drawn_shows_the_default_image():
    async def executor(job, *args):
        return job(*args)

    camera = Camera(executor)
    camera._image = None
    camera.online = True
    with patch.object(Camera, "_map_data", None):
        assert await camera.async_camera_image() == b"vide"


def test_map_data_of_a_disconnected_robot_can_be_sent():
    # Avant : une image PIL, que Home Assistant ne sait pas envoyer (erreur 500).
    assert isinstance(DreameVacuumMapDataJsonRenderer().disconnected_map_image, bytes)
