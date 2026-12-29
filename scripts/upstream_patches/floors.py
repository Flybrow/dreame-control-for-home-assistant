"""Étages enregistrés (dreame/map.py) : un étage que le cloud n'a pas donné n'est pas un étage supprimé."""

from __future__ import annotations

from .tools import WORK, edit, replace_once


def missing_floor_kept(t: str) -> str:
    """Lecture de la liste des étages, chacun dans son fichier. L'amont la disait lue avant de les
    télécharger et oubliait ceux qui manquaient : HA demandait d'associer de nouveau les pièces, et leurs
    entités sortaient du registre. Un étage manquant est gardé s'il était connu, et la liste relue aux trois
    relevés suivants, puis toutes les dix minutes."""
    where = "dreame/map.py"
    for old, new in (
        (
            "        self._need_map_list_request: bool = None\n",
            "        self._need_map_list_request: bool = None\n"
            "        self._saved_maps_complete = False\n"
            "        self._listed_maps: int = None\n"
            "        self._map_list_retries = 0\n"
            "        self._map_list_time = 0\n",
        ),
        (
            "            if (self._map_list_object_name and self._need_map_list_request is None) or (\n",
            "            if self._need_map_list_request is False and not self._saved_maps_complete:\n"
            "                if time.monotonic() - self._map_list_time > 600:\n"
            "                    self._need_map_list_request = None\n"
            "\n"
            "            if (self._map_list_object_name and self._need_map_list_request is None) or (\n",
        ),
        (
            "    def request_next_map_list(self) -> None:\n        self._need_map_list_request = True\n",
            "    def request_next_map_list(self) -> None:\n"
            "        if self._need_map_list_request is not None:  ## None: read at the next update anyway, even while cleaning\n"
            "            self._need_map_list_request = True\n"
            "            self._map_list_retries = 0\n",
        ),
        (
            "    def request_map_list(self) -> None:\n",
            "    def request_map_list(self) -> None:\n"
            '        """Read the saved maps. When one could not be: again at the next three updates, then every ten minutes."""\n'
            "        self._map_list_time = time.monotonic()\n"
            "        try:\n"
            "            self._read_map_list()\n"
            "        finally:\n"
            "            if self._need_map_list_request is False and not self._saved_maps_complete:\n"
            "                if self._map_list_retries < 3:\n"
            "                    self._map_list_retries += 1\n"
            "                    self._need_map_list_request = None\n"
            "\n"
            "    def _read_map_list(self) -> None:\n",
        ),
        (
            "                self._need_map_list_request = False\n"
            "                try:\n"
            "                    map_info = json.loads(response.decode())\n",
            "                self._need_map_list_request = False\n"
            "                self._saved_maps_complete = False\n"
            "                missing = 0\n"
            "                try:\n"
            "                    map_info = json.loads(response.decode())\n",
        ),
        (
            '                                _LOGGER.warning("Get Saved Map Object failed: %s", ex)\n'
            "                                return\n",
            '                                _LOGGER.warning("Get Saved Map Object failed: %s", ex)\n'
            "                            if not raw_map:\n"
            "                                missing += 1\n",
        ),
        (
            '                                _LOGGER.error("Parse saved map failed: %s", traceback.format_exc())\n'
            "                                return\n",
            '                                _LOGGER.error("Parse saved map failed: %s", traceback.format_exc())\n'
            "                                saved_map_data = None\n",
        ),
        (
            "                                map_list[saved_map_data.map_id] = saved_map_data\n",
            "                                map_list[saved_map_data.map_id] = saved_map_data\n"
            "                            else:\n"
            "                                missing += 1\n",
        ),
        (
            "                    if map_id not in map_list and map_id != selected_map_id:\n",
            "                    if not missing and map_id not in map_list and map_id != selected_map_id:\n",
        ),
        (
            "                if changed == True:\n"
            "                    self._refresh_map_list()\n"
            "                    if self._map_data:\n"
            "                        self._map_data_changed(True)\n"
            "                    self.request_next_recovery_map_list()\n",
            "                self._saved_maps_complete = not missing\n"
            "                self._listed_maps = len(map_list) + missing\n"
            "                if changed == True:\n"
            "                    self._refresh_map_list()\n"
            "                    if self._map_data:\n"
            "                        self._map_data_changed(True)\n"
            "                    self.request_next_recovery_map_list()\n",
        ),
        (
            "    @property\n    def map_list(self) -> list[int] | None:\n        return self._saved_map_data.keys()\n",
            "    @property\n"
            "    def saved_maps_read(self) -> bool:\n"
            '        """False until every saved map of the list was read: one that is not there may not be deleted."""\n'
            "        if self._map_list_object_name:\n"
            "            return self._saved_maps_complete\n"
            "        return self._map_data is not None  ## No list: the saved map comes with the live one\n"
            "\n"
            "    @property\n    def map_list(self) -> list[int] | None:\n        return self._saved_map_data.keys()\n",
        ),
    ):
        t = replace_once(t, old, new, where)
    return t


def floor_of_the_robot(t: str) -> str:
    """Étage de la carte en direct : l'amont l'ajoute quand il n'en connaît aucun, sinon il attend la liste. Quand
    c'est lui que la liste n'a pas pu donner, il restait inconnu, et un autre passait pour celui du robot."""
    where = "dreame/map.py"
    t = replace_once(
        t,
        "                    if not self._map_list:\n                        saved_map_data.last_updated = time.time()\n",
        "                    if not self._map_list or self.floors_known is False:  ## This one may be the missing one\n"
        "                        self._selected_map_id = saved_map_data.map_id\n"
        "                        saved_map_data.last_updated = time.time()\n",
        where,
    )
    return replace_once(
        t,
        "    @property\n    def saved_maps_read(self) -> bool:\n",
        "    @property\n"
        "    def floors_known(self) -> bool | None:\n"
        '        """Floors are numbered in order: while one of the list is missing, the numbers of the next ones are wrong.\n'
        '        None: no list, or not read yet."""\n'
        "        if self._listed_maps is None:\n"
        "            return None\n"
        "        return self._saved_maps_complete or len(self._saved_map_data) >= self._listed_maps\n"
        "\n"
        "    @property\n    def saved_maps_read(self) -> bool:\n",
        where,
    )


def maps_read(t: str) -> str:
    """Le même renseignement pour les entités. Un robot qui vient de démarrer peut annoncer sa liste d'étages
    sans dire encore où elle est ; la carte en direct arrive alors avec le seul étage courant."""
    return replace_once(
        t,
        "    def set_update_error(self, ex=None) -> None:\n",
        "    @property\n"
        "    def maps_read(self) -> bool:\n"
        '        """All the floors and rooms of the robot are known: those that are not there are deleted."""\n'
        "        maps = self._device._map_manager\n"
        "        if maps is None:\n"
        "            return True\n"
        "        if DreameVacuumProperty.MAP_LIST.value in self._device.data and not maps._map_list_object_name:\n"
        "            return False  # The robot has a list of floors, and did not say yet where it is\n"
        "        return maps.saved_maps_read\n"
        "\n"
        "    def set_update_error(self, ex=None) -> None:\n",
        "coordinator.py",
    )


def entities_kept_until_then(t: str, where: str) -> str:
    """Entités des pièces et des étages : retirées du registre quand la carte dit qu'ils n'existent plus, pas
    quand elle n'est pas lue. Un démarrage de HA pendant que le compte était injoignable les retirait
    toutes, jusqu'à la lecture suivante : introuvables dans les tableaux de bord et les automatisations."""
    return replace_once(
        t,
        "    registry = entity_registry.async_get(coordinator.hass)\n",
        "    if not coordinator.maps_read:\n"
        "        return\n"
        "\n"
        "    registry = entity_registry.async_get(coordinator.hass)\n",
        where,
    )


def patch_floors() -> None:
    edit(WORK / "dreame" / "map.py", lambda t: floor_of_the_robot(missing_floor_kept(t)))
    edit(WORK / "coordinator.py", maps_read)
    for where in ("camera.py", "number.py", "select.py"):
        edit(WORK / where, lambda t, where=where: entities_kept_until_then(t, where))
