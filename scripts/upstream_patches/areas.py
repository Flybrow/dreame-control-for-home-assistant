"""Action `vacuum.clean_area` de HA (vacuum.py) : pièces du robot associées à celles de la maison."""

from __future__ import annotations

from .tools import WORK, edit, replace_once


def rooms_changed_once_read(t: str) -> str:
    """Réparation « les pièces ont changé » : l'amont la créait dès que les pièces lues différaient de
    celles associées, donc à chaque démarrage (cartes pas encore reçues, puis étage courant seul) et
    pendant qu'une nouvelle carte attend une décision. HA la garde jusqu'au redémarrage suivant ; à partir de
    la 2027.1, elle se retire quand les pièces sont de nouveau celles associées."""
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
        "        if last_seen is None or not self.coordinator.maps_read:\n"
        "            return\n"
        "\n"
        "        ## No room at all: map not received yet, or a new one waiting for a decision\n"
        "        current_ids = {seg.id for seg in self._get_segments()}\n"
        "        if current_ids and current_ids != {seg.id for seg in last_seen}:\n"
        "            self.async_create_segments_issue()\n"
        '        elif current_ids and hasattr(self, "async_delete_segments_issue"):  # Home Assistant 2027.1\n'
        "            self.async_delete_segments_issue()\n",
        "vacuum.py",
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


def refused_while_a_floor_is_missing(t: str) -> str:
    """Pièces notées par HA avec le numéro de leur étage. Les étages sont numérotés dans l'ordre : tant que l'un
    d'eux n'est pas lu, ce numéro peut désigner un autre étage, où l'action nettoierait la même pièce. Sans la
    liste des étages, celui du robot est le seul connu : il suffit que ce soit le seul associé."""
    t = replace_once(
        t,
        "        if selected_map is None or selected_map.map_index is None:\n"
        '            self.coordinator.raise_error(None, ServiceValidationError, "rooms_floor_unknown")\n',
        "        if selected_map is None or selected_map.map_index is None or not self._floors_numbered():\n"
        '            self.coordinator.raise_error(None, ServiceValidationError, "rooms_floor_unknown")\n',
        "vacuum.py",
    )
    return replace_once(
        t,
        "    async def async_clean_segments(self, segment_ids: list[str], **kwargs) -> None:\n",
        "    def _floors_numbered(self) -> bool:\n"
        '        """The rooms mapped to areas are those of the floors that have their numbers now."""\n'
        "        known = self.device._map_manager.floors_known\n"
        "        if known is None:  ## No list of the floors, or not read yet\n"
        '            numbers = {segment.id.partition("_")[0] for segment in self._get_segments()}\n'
        '            known = all(segment.id.partition("_")[0] in numbers for segment in self.last_seen_segments or ())\n'
        "        return known\n"
        "\n"
        "    async def async_clean_segments(self, segment_ids: list[str], **kwargs) -> None:\n",
        "vacuum.py",
    )


def rooms(t: str) -> str:
    for change in (rooms_changed_once_read, refused_when_nothing_is_cleaned, refused_while_a_floor_is_missing):
        t = change(t)
    return t


def patch_areas() -> None:
    edit(WORK / "vacuum.py", rooms)
