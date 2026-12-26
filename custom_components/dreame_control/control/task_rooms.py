"""Pièces terminées du nettoyage en cours.

Certains robots les annoncent (`completed_segments`). Pour les autres, une pièce est terminée quand
le robot la quitte pour une autre après y être resté assez longtemps (simplement traversée : non).
Quittée pour la base (recharge, lavage des serpillières), elle ne l'est pas forcément : on attend
de voir si le robot revient la finir ou nettoie ailleurs.

Suivi ici, d'après l'entité aspirateur (`current_segment` : pièce sous le robot), et non par
l'interface : une page ouverte en cours de route ou laissée cachée n'a pas vu le début.
"""

from __future__ import annotations

import time
from typing import Any

# Temps minimal passé dans une pièce pour la compter terminée en la quittant (s).
MIN_STAY = 60


class TaskRooms:
    """Pièces terminées d'un nettoyage (un nouveau suivi à chaque nettoyage)."""

    def __init__(self, attributes: Any) -> None:
        self.done: set[int] = set()
        # Pièces annoncées au départ : celles du nettoyage précédent, tant que le robot n'a pas
        # renvoyé sa carte.
        self._stale = attributes.get("completed_segments")
        # Pièce en cours (0 : aucune, ou robot à la base) et depuis quand.
        self._room = 0
        self._since = 0.0
        # Pièce quittée pour la base, peut-être pas finie.
        self._left = 0

    def observe(self, state: str, attributes: Any) -> None:
        """À chaque changement de l'aspirateur pendant le nettoyage."""
        reported = attributes.get("completed_segments")
        if reported != self._stale:
            self._stale = None
            self.done.update(reported or ())
        # Lavage à la station : Home Assistant dit « nettoyage », l'attribut « docked » est vrai.
        at_base = state in ("returning", "docked") or bool(attributes.get("docked"))
        if not at_base and state != "cleaning":
            # En pause ou en erreur (soulevé, déplacé) : le robot n'a pas changé de pièce.
            return
        now = time.monotonic()
        stayed = bool(self._room) and now - self._since >= MIN_STAY
        if stayed and self._left and self._left != self._room:
            self.done.add(self._left)
            self._left = 0
        # Aucune pièce sous le robot (seuil de porte, bord de carte) : toujours dans la même.
        room = 0 if at_base else attributes.get("current_segment") or self._room
        if room == self._room:
            return
        if stayed and at_base:
            self._left = self._room
        elif stayed:
            self.done.add(self._room)
        self._room, self._since = room, now
