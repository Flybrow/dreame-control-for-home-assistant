"""Robot simulé : le vrai pilote (appareil, cartes, historique), sans réseau.

Seul le transport est remplacé (`Transport`, qui répond de mémoire). L'intégration entière peut donc
être mise en place comme dans Home Assistant : `__init__.py`, les plateformes, `control/`."""

import json
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
from homeassistant.setup import async_setup_component

from custom_components.dreame_control import coordinator as coordinator_module
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame import DeviceException, DreameVacuumDevice
from custom_components.dreame_control.dreame.protocol import _run_callback
from custom_components.dreame_control.dreame.types import (
    PIID,
    CleaningHistory,
    DreameVacuumProperty as P,
    DreameVacuumStatus,
    DreameVacuumTaskStatus,
    MapData,
    MapImageDimensions,
    Obstacle,
    Point,
    Segment,
)

from .ha_tools import MockConfigEntry, mock_component

MAC = "AA:BB:CC:DD:EE:01"
# Propriétés auxquelles un vrai robot ne répond pas (code d'erreur).
SILENT = {
    P.MAP_SAVING, P.CLEANING_PROGRESS_INFO, P.OBJECT_NAME, P.MAP_DATA, P.OLD_MAP_DATA, P.MAP_LIST, P.RECOVERY_MAP_LIST,
    P.DRAINAGE_STATUS, P.LOW_WATER_WARNING, P.STREAM_STATUS, P.CRUISE_SCHEDULE, P.MATTER_QR_CODE,
}
# Robot chargé, à sa base ; toute autre propriété vaut 1.
VALUES = {
    P.STATE: 6, P.STATUS: DreameVacuumStatus.CHARGING.value, P.TASK_STATUS: DreameVacuumTaskStatus.COMPLETED.value,
    P.ERROR: 0, P.FAULTS: "", P.BATTERY_LEVEL: 100, P.CLEANING_MODE: 5123, P.SCHEDULE: "", P.TIMEZONE: "Europe/Paris",
    P.SERIAL_NUMBER: "R0000", P.DND_TASK: "[]", P.SHORTCUTS: "", P.VOICE_CHANGE: "", P.VOICE_CHANGE_STATUS: "",
    P.CLEANING_PAUSED: 0, P.SCHEDULED_CLEAN: 0, P.MAP_BACKUP_STATUS: 0, P.MAP_RECOVERY_STATUS: 0,
    P.OFF_PEAK_CHARGING: json.dumps({"enable": True, "startTime": "22:00", "endTime": "06:00"}),
    P.AUTO_SWITCH_SETTINGS: json.dumps([{"k": k, "v": 1} for k in (
        "AutoDry", "CleanType", "FillinLight", "LessColl", "StainIdentify", "CleanRoute", "SmartHost", "SuctionMax",
        "MeticulousTwist", "MaterialDirectionClean", "PetPartClean", "BackWashType", "CarpetFineClean", "SmartAutoWash",
        "LacuneMopScalable", "MopScalable2", "MopExtrSwitch", "ExtrFreq", "HotWash", "SmartDrying", "SmartAutoMop",
        "SbrushExtrSwitch", "StreamVoicePrompt", "MonitorPromptLevel", "UVLight",
    )]),
    P.AI_OBSTACLE_DETECTION: 255, P.DND_START: "22:00", P.DND_END: "08:00", P.FIRST_CLEANING_DATE: 1700000000,
    P.CLEANING_COUNT: 200, P.VOLUME: 50, P.VOICE_ASSISTANT_LANGUAGE: "EN",
}


class Transport:
    """À la place de DreameVacuumProtocol : répond de mémoire, compte connexions et fermetures."""

    device = device_cloud = None
    # Réponse aux ordres : 0 accepté, un autre code refusé, None pas de réponse.
    answer = 0
    # Réglages refusés (siid, piid) : le robot répond à chacun de ceux envoyés ensemble.
    refused = ()

    def __init__(self, model="r2205", *, prefer_cloud=True, dreame_cloud=True, reachable=True, refused=False):
        self.model, self.reachable, self.orders = model, reachable, []
        self.prefer_cloud, self.dreame_cloud = prefer_cloud, dreame_cloud
        self.connected, self.opened, self.closed = False, 0, 0
        self.cloud = SimpleNamespace(
            dreame_cloud=dreame_cloud, logged_in=not refused, connected=not refused, auth_failed=refused, auth_key=None,
            object_name="o", device_id="1", login=lambda: None, get_device_event=lambda *_a, **_k: [],
            get_properties=lambda *_a, **_k: [], get_device_property=lambda *_a, **_k: [],
            get_batch_device_datas=lambda *_a, **_k: {},
        )

    def connect(self, *_callbacks):
        if not self.reachable:
            raise DeviceException(key="device_unavailable")
        self.opened += 1
        self.connected = True
        return {"model": f"dreame.vacuum.{self.model}", "mac": MAC, "fw_ver": "4.3.9_3000", "hw_ver": "Linux", "did": "1"}

    def disconnect(self):
        self.closed += 1
        self.connected = False

    def get_properties(self, items, *_args, **_kwargs):
        if not self.reachable:
            self.connected = False
            raise DeviceException(key="device_unavailable")
        asked = [(item, P(int(item["did"]))) for item in items]
        return [
            {**item, "code": -1} if prop in SILENT else {**item, "code": 0, "value": VALUES.get(prop, 1)}
            for item, prop in asked
        ]

    def _ordered(self, order):
        """Ordre reçu par le robot : code de sa réponse, ou erreur s'il n'en donne pas."""
        self.orders.append(order)
        if self.answer is None:
            raise DeviceException(key="cloud_unreachable")
        return self.answer

    def set_property(self, siid, piid, value, *_args, **_kwargs):
        return self.set_properties([(siid, piid, value)])

    def set_properties(self, values, **_kwargs):
        code = self._ordered(values)
        return [{"siid": s, "piid": p, "code": -1 if (s, p) in self.refused else code} for s, p, _value in values]

    def action(self, *args, **_kwargs):
        # Modifier un raccourci : le robot répond aussi « 0 » dans sa sortie.
        out = [{"piid": 1, "value": "0"}] if "EDIT_COMMAND" in str(args) and self.answer == 0 else []
        return {"code": self._ordered(args), "out": out}

    def _later(self, order, callback, args):
        """Envoi sans attendre : la réponse arrive au rappel, vide si le robot n'en donne pas."""
        try:
            response = order(*args)
        except DeviceException:
            response = None
        _run_callback(callback, response)

    def action_async(self, callback, *args, **_kwargs):
        self._later(self.action, callback, args)


def floor(map_id, rooms, *, saved=True, obstacles=0, side=100, version=1):
    """Carte d'un étage : pièces rangées par cinq (enregistrée, ou en direct)."""
    data = MapData()
    data.version, data.frame_id = version, 1
    data.map_id, data.saved_map_id = map_id if saved else 900 + map_id, map_id
    data.dimensions = MapImageDimensions(0, 0, side, side, 50)
    data.pixel_type = np.zeros((side, side), np.uint8)
    data.data = bytes(side * side)
    data.segments = {}
    step = side // 5
    for i in range(1, rooms + 1):
        x, y = (i - 1) % 5 * step, (i - 1) // 5 * step
        data.pixel_type[x : x + step, y : y + step] = i
        room = Segment(
            i, x, y, x + step - 1, y + step - 1, (x + step // 2) * 50, (y + step // 2) * 50, type=0,
            custom_name=f"Pièce {i}", neighbors=[j for j in (i - 1, i + 1) if 0 < j <= rooms], cleaning_times=1,
            suction_level=1, water_volume=2, cleaning_mode=2, order=i,
        )
        room.set_name()
        data.segments[i] = room
    # Réglages par pièce : puissance, eau + 1, passages, ordre, mode, trajet.
    data.cleanset = {str(i): [1, 3, 1, i, 2, 33] for i in range(1, rooms + 1)}
    data.rotation, data.empty_map, data.saved_map, data.saved_map_status = 0, False, saved, 2
    data.map_index, data.map_name, data.custom_name = map_id, f"Map {map_id}", f"Étage {map_id}"
    data.no_go_areas, data.no_mopping_areas, data.virtual_walls = [], [], []
    data.charger_position = data.robot_position = Point(500, 500, 0)
    data.docked = True
    data.timestamp_ms, data.last_updated = int(time.time() * 1000), time.time()
    data.obstacles = {
        str(i): Obstacle(1000 + 50 * i, 1000, 128 + i % 8, 80, str(i), f"ali/{i}.jpg", "key", 0, 0, 10, 10, 2, 0, i)
        for i in range(obstacles)
    }
    return data


def past_cleanings(count, mapping):
    """Derniers nettoyages, comme les donne le cloud."""
    values = {
        P.STATUS: 1, P.CLEANING_TIME: 40, P.CLEANED_AREA: 55, P.SUCTION_LEVEL: 1, P.CLEAN_LOG_STATUS: 1, P.WATER_TANK: 1,
    }
    return [
        CleaningHistory(
            [
                *({"piid": PIID(prop, mapping), "value": value} for prop, value in values.items()),
                {"piid": PIID(P.CLEANING_START_TIME, mapping), "value": 1766900000 - i * 86400},
                {"piid": PIID(P.CLEAN_LOG_FILE_NAME, mapping), "value": f"ali/log/{i}.tbz2,key{i}"},
            ],
            mapping,
        )
        for i in range(count)
    ]


@contextmanager
def simulated(hass, *, floors=1, rooms=3, obstacles=2, version=1, timers=False, **transport):
    """Dans ce bloc, le pilote parle à un robot simulé ; rend la liste des appareils créés (un par
    chargement). `version` : format de ses cartes. `timers` : laisse tourner leurs relevés périodiques."""
    made = []

    def make(*args, **kwargs):
        device = DreameVacuumDevice(*args, **kwargs)
        maps = device._map_manager
        device._protocol = maps._protocol = Transport(**transport)
        if not timers:
            maps.schedule_update = lambda *_a, **_k: None
        maps._saved_map_data = {i: floor(i, rooms, version=version) for i in range(1, floors + 1)}
        maps._map_list = list(maps._saved_map_data)
        maps._selected_map_id = 1
        maps._map_data = floor(1, rooms, saved=False, obstacles=obstacles, version=version)
        maps._ready = True
        device.status._cleaning_history = past_cleanings(3, device.property_mapping)
        device.data[P.MULTI_FLOOR_MAP.value] = 1
        made.append(device)
        return device

    for dependency in ("frontend", "http", "image_upload", "panel_custom", "websocket_api"):
        mock_component(hass, dependency)
    hass.http = Mock(async_register_static_paths=AsyncMock())
    with (
        patch.object(coordinator_module, "DreameVacuumDevice", make),
        patch("homeassistant.components.panel_custom.async_register_panel", AsyncMock()),
        patch("homeassistant.components.frontend.async_remove_panel", Mock()),
        patch("custom_components.dreame_control.control.panel.add_extra_js_url", Mock()),
        patch("custom_components.dreame_control.control.panel.remove_extra_js_url", Mock()),
    ):
        yield made


def configured(hass, **options):
    """Robot configuré avec un compte Dreame, pas encore chargé ; rend l'entrée."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=MAC.lower(),
        title="Robot",
        data={
            "name": "Robot", "host": "127.0.0.1", "token": "0" * 32, "mac": MAC, "did": "1", "auth_key": None,
            "username": "u", "password": "p", "country": "eu", "account_type": "dreame",
        },
        options={"notify": [], "color_scheme": "Dreame Light", "icon_set": "Dreame", "prefer_cloud": True, **options},
    )
    entry.add_to_hass(hass)
    return entry


async def started(hass, **options):
    """Démarrage de l'intégration avec ce robot ; rend l'entrée, chargée ou non."""
    entry = configured(hass, **options)
    await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    return entry


async def last_redraw(hass):
    """Carte redessinée 0,2 s après un ordre : ce minuteur finit seul, parfois après le déchargement."""
    for timer in threading.enumerate():
        if getattr(getattr(timer, "function", None), "__name__", "") == "_refresh_map":
            await hass.async_add_executor_job(timer.join, 5)
