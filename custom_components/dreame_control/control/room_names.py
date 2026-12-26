"""Nom d'une pièce tel qu'il est affiché : traduit, comme dans les entités et l'interface.

Le pilote nomme en anglais une pièce choisie dans la liste de l'appli (« Kitchen ») ou sans nom
(« Room 3 ») ; l'entité de base la traduit (« Cuisine », « Pièce 3 »).
"""

from __future__ import annotations

from ..entity import DreameVacuumEntity


class _Names(DreameVacuumEntity):
    """Seulement les traductions de l'entité de base : aucune entité n'est créée."""

    def __init__(self, coordinator) -> None:  # noqa: D107 - pas d'initialisation d'entité
        self.coordinator = coordinator


def room_name(coordinator, segment, segment_id: int) -> str:
    return _Names(coordinator)._localize_segment_name(segment, segment_id)


def room_names(coordinator, map_data) -> dict[str, str]:
    """Noms des pièces d'une carte (de n'importe quel étage), par numéro."""
    segments = getattr(map_data, "segments", None) or {}
    return {str(sid): room_name(coordinator, segment, sid) for sid, segment in segments.items()}
