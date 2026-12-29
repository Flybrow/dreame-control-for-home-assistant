"""Robot à plusieurs étages pour les tests : vrai pilote (appareil, gestionnaire de cartes et son
éditeur), seul le transport est simulé. Aucun minuteur : `read_maps()` joue la relecture différée.
"""

import base64
import copy
import json
import struct
import zlib
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np

from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.map import DreameVacuumMapDecoder
from custom_components.dreame_control.dreame.types import (
    Area,
    DreameVacuumProperty as P,
    DreameVacuumStatus as S,
    DreameVacuumTaskStatus as T,
    MapData,
    MapImageDimensions,
    Point,
    Segment,
)

# Identifiant de la carte en direct : jamais celui de la carte enregistrée.
LIVE_ID = 17
# Nouvelle carte en attente de décision : son identifiant une fois gardée.
NEW_ID = 42


def floor(map_id, zones=()):
    """Carte enregistrée d'un étage : une pièce, et des zones interdites (x0, y0, x1, y1)."""
    data = MapData()
    data.version = 1
    data.map_id = data.saved_map_id = map_id
    data.frame_id = 1
    data.dimensions = MapImageDimensions(0, 0, 40, 40, 50)
    data.pixel_type = np.full((40, 40), 1, np.uint8)
    data.data = bytes(1600)
    room = Segment(1, 0, 0, 500, 500, 250, 250)
    room.type = 0
    data.segments = {1: room}
    data.rotation = 0
    data.saved_map = True
    data.saved_map_status = 2
    data.empty_map = False
    data.no_go_areas = areas(zones)
    data.no_mopping_areas, data.virtual_walls = [], []
    data.charger_position = data.robot_position = Point(0, 0, 0)
    data.docked = True
    data.timestamp_ms = 1752478200000
    data.last_updated = 1752478200.0
    return data


def map_frame(data, width=40, height=40, *, kind="I", number=1):
    """Image de carte telle que le robot l'envoie : en-tête, cases, puis le reste en JSON. `kind` : « I »
    carte entière, « P » ce qui a changé depuis la précédente."""
    header = struct.pack("<hhB", 3, number, ord(kind)) + struct.pack("<11h", 100, 100, 0, 0, 0, 0, 50, width, height, 0, 0)
    raw = zlib.compress(header + bytes([4]) * (width * height) + json.dumps(data).encode())
    return base64.b64encode(raw).decode().replace("/", "_").replace("+", "-")


def areas(zones):
    return [Area(x0, y0, x1, y0, x1, y1, x0, y1) for x0, y0, x1, y1 in zones]


class MapRobot:
    """Le robot lui-même : ses étages, celui où il est, les ordres reçus ; `device` est le pilote."""

    def __init__(self, monkeypatch, floors, current, *, dreame_cloud=True):
        self.floors = {f.map_id: copy.deepcopy(f) for f in floors}
        self.current = current
        # Clés JSON des ordres : « sm » étage, « cm » suppression, « cw » nouvelle carte, « vw » zones.
        self.refuses = set()
        self.loses_answer_to = set()  # exécutés, mais la réponse n'arrive pas
        self.orders = []
        self.device = device = DreameVacuumDevice(
            "Robot", "127.0.0.1", "0" * 32, username="u", password="p", country="eu", prefer_cloud=True,
            account_type="dreame" if dreame_cloud else "mi",
        )
        cloud = SimpleNamespace(dreame_cloud=dreame_cloud, logged_in=True, connected=True, object_name="o", device_id="1")
        cloud.get_device_property = cloud.get_properties = lambda *a, **k: []
        device._protocol = SimpleNamespace(
            cloud=cloud, device_cloud=None, dreame_cloud=dreame_cloud, prefer_cloud=True, connected=True,
            action=self._receive, action_async=self._receive_async,
            get_properties=lambda *a, **k: [], set_property=lambda *a, **k: [{"code": 0}], disconnect=lambda: None,
        )
        device.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
        device.data[P.MULTI_FLOOR_MAP.value] = 1
        device.data[P.STATUS.value] = S.CHARGING.value
        device.data[P.TASK_STATUS.value] = T.COMPLETED.value
        device.capability.lidar_navigation = True
        device.capability.backup_map = False
        device.schedule_update = MagicMock()
        self.maps = maps = device._map_manager
        maps._protocol = device._protocol
        maps.schedule_update = MagicMock()
        maps.editor.refresh_map = maps.editor._refresh_map
        maps._map_list_object_name = "list"
        maps._get_interim_file_data = lambda *_: json.dumps(
            {"mapstr": [{"map": str(i)} for i in self.floors], "curr_id": self.current}
        ).encode()
        monkeypatch.setattr(
            DreameVacuumMapDecoder, "decode_saved_map", staticmethod(lambda raw, *_a: copy.deepcopy(self.floors[int(raw)]))
        )
        self.read_maps()
        self.shows(current)

    def _receive(self, _siid, _aiid, parameters=None, *_a, **_k):
        order = json.loads(parameters[0]["value"])
        kind = next(iter(order))
        self.orders.append(order)
        if kind in self.refuses:
            return {"code": -1}
        if kind == "sm":
            self.current = order["mapid"]
        elif kind == "cm":
            del self.floors[order["mapid"]]
        elif kind == "vw":
            self.floors[self.current].no_go_areas = areas(order["vw"]["rect"])
        return None if kind in self.loses_answer_to else {"code": 0, "out": []}

    def _receive_async(self, callback, siid, aiid, parameters=None, *_a, **_k):
        callback(self._receive(siid, aiid, parameters))

    def shows(self, saved_map_id):
        """Carte en direct reçue du robot. `NEW_ID` : nouvelle carte en attente de décision
        (l'étage sélectionné reste celui d'avant)."""
        new = saved_map_id == NEW_ID
        live = copy.deepcopy(self.floors[self.current if new else saved_map_id])
        live.map_id, live.saved_map_id = LIVE_ID, saved_map_id
        live.saved_map, live.temporary_map = False, new
        self.maps._map_data, self.maps._current_map_id = live, live.map_id
        if not new:
            self.maps._selected_map_id = saved_map_id

    def read_maps(self):
        """Liste des cartes enregistrées relue dans le cloud (quelques secondes après un ordre)."""
        self.maps._need_map_list_request = True
        self.maps.request_map_list()

    @property
    def displayed(self):
        """Étage affiché par l'interface."""
        return self.device.status.current_map.saved_map_id

    def zones(self, map_id):
        return [(a.x0, a.y0, a.x2, a.y2) for a in self.floors[map_id].no_go_areas]
