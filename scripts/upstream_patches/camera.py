"""Caméra de la carte (camera.py) : vues HTTP, jeton des liens, images dessinées à la demande."""

from __future__ import annotations

import re

from .tools import DOMAIN, WORK, drop, edit, fail, regex_sub, replace_once


def patch_camera() -> None:
    def fn(t: str) -> str:
        # Vues HTTP sous un préfixe propre : coexistence avec dreame_vacuum.
        t = regex_sub(t, r'"/api/camera_(?!proxy/)', f'"/api/{DOMAIN}/camera_', "camera.py", 8)
        t = regex_sub(t, r'"api:camera:', f'"api:{DOMAIN}:', "camera.py", 4)
        # Cartes (réponses authentifiées) : jamais gardées par un cache partagé (proxy inverse).
        t = regex_sub(
            t,
            re.escape('"public, max-age=7776000, immutable"'),
            '"private, max-age=7776000, immutable"',
            "camera.py",
            2,
        )
        # Une seule inscription des vues, même avec plusieurs appareils.
        t = replace_once(
            t,
            '        camera = hass.data["camera"]\n        hass.http.register_view(CameraObstacleView(camera))',
            "        camera = hass.data[DATA_COMPONENT]\n"
            '        if hass.data.setdefault(DOMAIN + "_views", False):\n'
            "            return\n"
            '        hass.data[DOMAIN + "_views"] = True\n'
            "        hass.http.register_view(CameraObstacleView(camera))",
            "camera.py",
        )
        for change in (our_cameras_only, usual_tokens, prepared_like_any_camera, drawn_on_demand, live_map_in_reach):
            t = change(t)
        return t

    edit(WORK / "camera.py", fn)
    summary = '    """Class to manage fetching Dreame Vacuum data from single endpoint."""\n'
    edit(
        WORK / "coordinator.py",
        lambda t: replace_once(
            t,
            summary,
            f"{summary}\n    live_map = None  ## Camera of the live map, while it is loaded (camera.py)\n",
            "coordinator.py",
        ),
    )


def our_cameras_only(t: str) -> str:
    """Vues HTTP : 404 pour la caméra d'une autre intégration (l'amont répondait par une erreur 500)."""
    t = replace_once(
        t,
        "class CameraObstacleView(CameraView):\n",
        "class MapCameraView(CameraView):\n"
        '    """Images of our own cameras: any other camera is unknown here."""\n'
        "\n"
        "    async def handle(self, request: web.Request, camera: Camera) -> web.Response:\n"
        '        """Serve one of our cameras."""\n'
        "        if not isinstance(camera, DreameVacuumCameraEntity):\n"
        "            raise web.HTTPNotFound()\n"
        "        return await self.serve(request, camera)\n"
        "\n\n"
        "class CameraObstacleView(CameraView):\n",
        "camera.py",
    )
    head, sep, views = t.partition("class CameraObstacleView(CameraView):\n")
    views = sep + views
    count = views.count("(CameraView):\n")
    if count != 4 or views.count("    async def handle(self, request: web.Request, camera: Camera) -> web.Response:\n") != count:
        fail("camera.py : vues HTTP inattendues")
    return head + views.replace("(CameraView):\n", "(MapCameraView):\n").replace("    async def handle(", "    async def serve(")


def usual_tokens(t: str) -> str:
    """Jeton des liens (plan, historique, photos d'obstacles) : renouvelé toutes les 5 min, comme
    pour toute caméra de HA. L'amont le gardait une heure : un lien copié restait ouvert à tous,
    sans connexion, jusqu'à deux heures."""
    for old in (
        "    TOKEN_CHANGE_INTERVAL,\n",
        "DREAME_TOKEN_CHANGE_INTERVAL: Final = timedelta(minutes=60)\n",
        "        self._access_token_update_counter = 0\n",
    ):
        t = replace_once(t, old, "", "camera.py")
    t = replace_once(t, "from datetime import datetime, timedelta\n", "from datetime import datetime\n", "camera.py")
    return drop(t, "camera.py", "DreameVacuumCameraEntity.async_update_token")


def prepared_like_any_camera(t: str) -> str:
    """Caméra préparée par Home Assistant (`Camera.__init__`). L'amont recopiait une partie de ce que
    faisait une ancienne version : la fenêtre de la caméra, qui demande ses capacités, recevait une
    erreur (`camera/capabilities`)."""
    where = "camera.py"
    t = replace_once(
        t,
        "    _webrtc_provider = None\n"
        "    _legacy_webrtc_provider = None\n"
        "    _supports_native_sync_webrtc = False\n"
        "    _supports_native_async_webrtc = False\n",
        "",
        where,
    )
    t = replace_once(
        t,
        "        super().__init__(coordinator, description)\n"
        "        self.content_type = PNG_CONTENT_TYPE\n"
        "        self.stream = None\n"
        "        self.access_tokens = collections.deque([], 2)\n"
        "        self.async_update_token()\n"
        "        self._rtsp_to_webrtc = False\n",
        "        super().__init__(coordinator, description)\n"
        "        Camera.__init__(self)\n"
        "        self.content_type = PNG_CONTENT_TYPE\n",
        where,
    )
    t = replace_once(t, "import collections\n", "", where)
    return replace_once(
        t,
        "    CameraView,\n    ENTITY_ID_FORMAT,\n    DEFAULT_CONTENT_TYPE,\n",
        "    CameraView,\n    DATA_COMPONENT,\n    ENTITY_ID_FORMAT,\n    DEFAULT_CONTENT_TYPE,\n",
        where,
    )


def drawn_on_demand(t: str) -> str:
    """Image d'attente, et carte floutée d'un robot déconnecté : dessinées quand un écran les demande,
    dans l'exécuteur. Elles l'étaient dans la boucle d'événements : la première au chargement, la
    seconde à chaque coupure (0,1 s sur un PC)."""
    t = replace_once(
        t,
        "        if self.map_index == 0 and not self.map_data_json:\n"
        "            self._image = self._renderer.default_map_image\n"
        "\n",
        "",
        "camera.py",
    )
    t = replace_once(
        t,
        "                if not img_bytes:\n                    img_bytes = self._default_map_image\n\n",
        "",
        "camera.py",
    )
    # Ses deux moteurs de rendu partent avec la caméra : rien à faire de plus.
    t = drop(t, "camera.py", "DreameVacuumCameraEntity.__del__")
    t = replace_once(
        t,
        "            self._state = STATE_UNAVAILABLE\n"
        "            self._image = self._default_map_image\n",
        "            self._state = STATE_UNAVAILABLE\n"
        "            self._image = None  # Drawn on demand (async_camera_image)\n",
        "camera.py",
    )
    t = replace_once(
        t,
        "        if self.device and self._image and not self.device.cloud_connected:\n",
        "        if self.device and not self.device.cloud_connected:\n",
        "camera.py",
    )
    return replace_once(
        t,
        "            finally:\n"
        "                self._should_poll = True\n"
        "        return self._image\n",
        "            finally:\n"
        "                self._should_poll = True\n"
        "        if self._image is None and self._render_task is not None and not self._render_task.done():\n"
        "            await asyncio.shield(self._render_task)  # Being drawn for another request\n"
        "        if self._image is None:\n"
        "            image = await self.coordinator.hass.async_add_executor_job(lambda: self._default_map_image)\n"
        "            if self._image is None:  # The map may be back meanwhile\n"
        "                self._image = image\n"
        "        return self._image\n",
        "camera.py",
    )


def live_map_in_reach(t: str) -> str:
    """Plan en direct connu du coordinateur, avec ses textes : l'interface les reprend pour sa carte
    native (control/native_map.py), sans fouiller les caméras de Home Assistant."""
    t = replace_once(
        t,
        "        await super().async_added_to_hass()\n\n        @callback\n        def on_config_update(event) -> None:\n",
        "        await super().async_added_to_hass()\n"
        "        if self.map_index == 0 and not self.wifi_map and not self.map_data_json:\n"
        "            self.coordinator.live_map = self\n"
        '            self.async_on_remove(partial(setattr, self.coordinator, "live_map", None))\n'
        "\n        @callback\n        def on_config_update(event) -> None:\n",
        "camera.py",
    )
    return replace_once(
        t,
        "    @property\n    def _segment_names(self) -> dict[int, str]:\n",
        "    @property\n"
        "    def labels(self) -> dict[str, Any]:\n"
        '        """Room names, texts and units of a map renderer, in the language of Home Assistant."""\n'
        '        return {"segment_names": self._segment_names, "locale": self._locale, "imperial": self._imperial}\n'
        "\n"
        "    @property\n    def _segment_names(self) -> dict[int, str]:\n",
        "camera.py",
    )
