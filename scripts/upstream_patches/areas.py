"""Action `vacuum.clean_area` de HA (vacuum.py) : pièces du robot associées à celles de la maison."""

from __future__ import annotations

from .tools import WORK, edit, replace_once


def rooms_changed_once_read(t: str) -> str:
    """Réparation « les pièces ont changé » : l'amont la créait dès que les pièces lues différaient de
    celles associées, donc à chaque démarrage (cartes pas encore reçues, puis étage courant seul) et
    pendant qu'une nouvelle carte attend une décision. HA la garde jusqu'au redémarrage suivant."""
    return replace_once(
        t,
        "        last_seen = self.last_seen_segments\n"
        "        if last_seen is None or self.device.status.map_list is None:\n"
        "            return\n"
        "\n"
        "        current_ids = {seg.id for seg in self._get_segments()}\n"
        "        last_seen_ids = {seg.id for seg in last_seen}\n"
        "\n"
        "        if current_ids != last_seen_ids:\n"
        "            self.async_create_segments_issue()\n",
        "        last_seen = self.last_seen_segments\n"
        "        maps = self.device._map_manager\n"
        "        if last_seen is None or maps is None or not maps.saved_maps_read:\n"
        "            return\n"
        "\n"
        "        ## No room at all: map not received yet, or a new one waiting for a decision\n"
        "        current_ids = {seg.id for seg in self._get_segments()}\n"
        "        if current_ids and current_ids != {seg.id for seg in last_seen}:\n"
        "            self.async_create_segments_issue()\n",
        "vacuum.py",
    )


def saved_maps_read(t: str) -> str:
    """Tous les étages sont-ils lus ? La carte en direct donne d'abord le sien, la liste vient après."""
    return replace_once(
        t,
        "    @property\n    def map_list(self) -> list[int] | None:\n        return self._saved_map_data.keys()\n",
        "    @property\n"
        "    def saved_maps_read(self) -> bool:\n"
        '        """False while the list of saved maps is still to be read."""\n'
        "        return not self._map_list_object_name or self._need_map_list_request is False\n"
        "\n"
        "    @property\n    def map_list(self) -> list[int] | None:\n        return self._saved_map_data.keys()\n",
        "dreame/map.py",
    )


def refused_when_nothing_is_cleaned(t: str) -> str:
    """Pièces d'un autre étage, ou étage inconnu : l'action réussissait sans que le robot bouge."""
    t = replace_once(
        t,
        "        if selected_map is None or selected_map.map_index is None:\n            return\n",
        "        if selected_map is None or selected_map.map_index is None:\n"
        '            self.coordinator.raise_error(None, ServiceValidationError, "rooms_floor_unknown")\n',
        "vacuum.py",
    )
    t = replace_once(
        t,
        "        if not int_segment_ids:\n            return\n",
        "        if not int_segment_ids:\n"
        '            self.coordinator.raise_error(None, ServiceValidationError, "rooms_other_floor")\n',
        "vacuum.py",
    )
    return replace_once(
        t,
        "from homeassistant.core import HomeAssistant, callback\n",
        "from homeassistant.core import HomeAssistant, callback\nfrom homeassistant.exceptions import ServiceValidationError\n",
        "vacuum.py",
    )


def patch_areas() -> None:
    edit(WORK / "vacuum.py", lambda t: refused_when_nothing_is_cleaned(rooms_changed_once_read(t)))
    edit(WORK / "dreame" / "map.py", saved_maps_read)
