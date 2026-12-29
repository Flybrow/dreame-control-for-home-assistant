"""Réglages par pièce (select.py, number.py) : une seule copie des pièces pour toutes les entités,
des bornes propres à chaque robot, une icône juste dès le chargement."""

from __future__ import annotations

from .tools import WORK, edit, replace_once


def shared_copy(t: str) -> str:
    """Copie des pièces, tenue par le coordinateur.

    Chaque entité avait la sienne et la comparait à celle du robot à chaque message reçu : avec
    douze pièces, plus de 250 comparaisons de toutes les pièces, dans la boucle d'événements."""
    where = "coordinator.py"
    t = replace_once(t, "import asyncio\n", "import asyncio\nimport copy\n", where)
    t = replace_once(
        t,
        "        self._washing = None\n",
        "        self._washing = None\n        self._rooms = {}\n        self._rooms_checked = set()\n",
        where,
    )
    return replace_once(
        t,
        "    async def _async_disconnect(self, device: DreameVacuumDevice) -> None:\n",
        "    def rooms(self, current: bool) -> dict:\n"
        '        """Rooms of the current map, or of the selected one, as the entities keep them.\n'
        "\n"
        "        The same copy for all of them, compared with the robot's once per update; it is\n"
        '        replaced when a room changes, never modified."""\n'
        "        if current not in self._rooms_checked:\n"
        "            self._rooms_checked.add(current)\n"
        "            status = self._device.status\n"
        "            rooms = status.current_segments if current else status.segments\n"
        "            if current not in self._rooms or self._rooms[current] != rooms:\n"
        "                self._rooms[current] = copy.deepcopy(rooms)\n"
        "        return self._rooms[current]\n"
        "\n"
        "    @callback\n"
        "    def async_update_listeners(self) -> None:\n"
        '        """Update the entities, with the rooms as they are now."""\n'
        "        self._rooms_checked.clear()\n"
        "        if self._device is None:  # Entry unloaded during an update: no robot, so nothing to remove\n"
        "            return\n"
        "        super().async_update_listeners()\n"
        "\n"
        "    async def _async_disconnect(self, device: DreameVacuumDevice) -> None:\n",
        where,
    )


def use_the_shared_copy(t: str, where: str) -> str:
    t = replace_once(
        t,
        "        self.segment = None\n"
        "        self.segments = None\n"
        "        if description.current_segments_only:\n"
        "            self.segments = copy.deepcopy(coordinator.device.status.current_segments)\n"
        "        else:\n"
        "            self.segments = copy.deepcopy(coordinator.device.status.segments)\n"
        "        if segment_id in self.segments:\n"
        "            self.segment = self.segments[segment_id]\n",
        "        self.segments = coordinator.rooms(description.current_segments_only)\n"
        "        self.segment = self.segments.get(segment_id)\n",
        where,
    )
    t = replace_once(
        t,
        "        if not self.entity_description.current_segments_only:\n"
        "            return self.device.status.segments\n"
        "        return self.device.status.current_segments\n",
        "        return self.coordinator.rooms(self.entity_description.current_segments_only)\n",
        where,
    )
    t = replace_once(t, "        if self.segments != device_segments:\n", "        if self.segments is not device_segments:\n", where)
    t = replace_once(
        t,
        "            self.segments = copy.deepcopy(device_segments)\n",
        "            self.segments = device_segments\n",
        where,
    )
    return replace_once(t, "import copy\n", "", where)


def available_read_once(t: str) -> str:
    """Disponibilité d'un réglage de pièce : une dizaine d'états du robot à consulter. Calculée une fois
    par mise à jour, au lieu de l'être ici puis par Home Assistant quand il écrit l'état."""
    where = "select.py"
    t = replace_once(
        t,
        "    @callback\n"
        "    def _handle_coordinator_update(self) -> None:\n"
        "        changed = False\n",
        "    @callback\n"
        "    def _handle_coordinator_update(self) -> None:\n"
        "        try:\n"
        "            self._update_from_robot()\n"
        "        finally:\n"
        "            self._available_now = None\n"
        "\n"
        "    def _update_from_robot(self) -> None:\n"
        "        changed = False\n",
        where,
    )
    t = replace_once(
        t,
        "        available = self.available\n        if available != self._options_available:\n",
        "        available = self._available_now = self.available\n        if available != self._options_available:\n",
        where,
    )
    t = replace_once(
        t,
        '    """Defines a Dreame Vacuum Segment select."""\n',
        '    """Defines a Dreame Vacuum Segment select."""\n'
        "\n"
        "    _available_now: bool | None = None  # Only while the state of an update is written\n",
        where,
    )
    head, sep, room = t.partition("class DreameVacuumSegmentSelectEntity(")
    return (
        head
        + sep
        + replace_once(
            room,
            '        """Return True if entity is available."""\n',
            '        """Return True if entity is available."""\n'
            "        if self._available_now is not None:\n"
            "            return self._available_now\n",
            where,
        )
    )


def limits_of_this_robot(t: str) -> str:
    """Bornes d'un nombre qui dépendent du robot : écrites sur l'entité. L'amont les écrivait dans la
    description, commune à tous les robots (celles du dernier valaient pour tous), et après coup Home
    Assistant gardait les premières lues."""
    where = "number.py"
    t = replace_once(
        t,
        "        if description.min_value_fn:\n"
        "            description.native_min_value = description.min_value_fn(coordinator.device)\n"
        "        if description.max_value_fn:\n"
        "            description.native_max_value = description.max_value_fn(coordinator.device)\n"
        "\n"
        "        super().__init__(coordinator, description)\n"
        "        self._generate_entity_id(ENTITY_ID_FORMAT)\n"
        "        self._attr_mode = description.mode\n",
        "        super().__init__(coordinator, description)\n"
        "        self._generate_entity_id(ENTITY_ID_FORMAT)\n"
        "        self._attr_mode = description.mode\n"
        "        self._set_limits()\n",
        where,
    )
    t = replace_once(
        t,
        "    @callback\n"
        "    def _handle_coordinator_update(self) -> None:\n"
        "        self._attr_native_value = super().native_value\n"
        "        if self.entity_description.min_value_fn:\n"
        "            self.entity_description.native_min_value = self.entity_description.min_value_fn(self.device)\n"
        "        if self.entity_description.max_value_fn:\n"
        "            self.entity_description.native_max_value = self.entity_description.max_value_fn(self.device)\n",
        "    def _set_limits(self) -> None:\n"
        '        """Limits that depend on the robot."""\n'
        "        if self.entity_description.min_value_fn:\n"
        "            self._attr_native_min_value = self.entity_description.min_value_fn(self.device)\n"
        "        if self.entity_description.max_value_fn:\n"
        "            self._attr_native_max_value = self.entity_description.max_value_fn(self.device)\n"
        "\n"
        "    @callback\n"
        "    def _handle_coordinator_update(self) -> None:\n"
        "        self._attr_native_value = super().native_value\n"
        "        self._set_limits()\n",
        where,
    )
    # Réglages d'une pièce : aucun n'a de bornes propres au robot.
    return replace_once(
        t,
        "                    if self.entity_description.min_value_fn:\n"
        "                        self.entity_description.native_min_value = self.entity_description.min_value_fn(self.device)\n"
        "                    if self.entity_description.max_value_fn:\n"
        "                        self.entity_description.native_max_value = self.entity_description.max_value_fn(self.device)\n",
        "",
        where,
    )


def icon_of_the_first_value(t: str) -> str:
    """Icône qui suit la valeur (volume) : choisie avant que la valeur soit lue, elle montrait « muet »
    jusqu'au premier message du robot, des heures plus tard s'il est à sa base."""
    return replace_once(
        t,
        "        self._set_limits()\n        self._attr_native_value = super().native_value\n",
        "        self._set_limits()\n        self._attr_native_value = super().native_value\n        self._set_id()\n",
        "number.py",
    )


def patch_rooms() -> None:
    edit(WORK / "coordinator.py", shared_copy)
    edit(WORK / "number.py", lambda t: icon_of_the_first_value(limits_of_this_robot(use_the_shared_copy(t, "number.py"))))
    edit(WORK / "select.py", lambda t: available_read_once(use_the_shared_copy(t, "select.py")))
