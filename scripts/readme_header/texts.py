"""Textes de l'en-tête, dans l'ordre des onglets de l'interface."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Texts:
    subtitle: str
    label: str
    """Description pour les lecteurs d'écran."""
    chips: tuple[str, str]
    items: tuple[tuple[str, str, str], ...]
    """Texte défilant : titre et deux lignes par écran."""
    still: tuple[str, str, str]
    """Résumé fixe, quand le système demande moins d'animations."""


TEXTS = {
    "en": Texts(
        subtitle="for Home Assistant",
        label="Dreame Control for Home Assistant: live map, map editor, schedules, settings, care, history",
        chips=("Free", "HACS"),
        items=(
            ("Live map", "The robot moving along its path,", "in 2D or 3D"),
            ("Map editor", "No-go zones, virtual walls,", "rooms and floors"),
            ("Schedules", "Home Assistant automations", "or the robot’s own schedules"),
            ("Settings", "Suction, station, carpets, sound…", "grouped by theme, with search"),
            ("Care", "Brushes and filter: what to replace,", "and when"),
            ("History", "Who started each cleaning,", "its map and its path"),
        ),
        still=("Live map in 2D or 3D", "Map editor · Schedules", "Settings · Care · History"),
    ),
    "fr": Texts(
        subtitle="pour Home Assistant",
        label="Dreame Control pour Home Assistant : carte en direct, éditeur de carte, programmations, réglages, entretien, historique",
        chips=("Gratuit", "HACS"),
        items=(
            ("Carte en direct", "Le robot sur son trajet,", "en 2D ou en 3D"),
            ("Éditeur de carte", "Zones interdites, murs virtuels,", "pièces et étages"),
            ("Programmations", "Automatisations Home Assistant", "ou programmations du robot"),
            ("Réglages", "Aspiration, station, tapis, son…", "par thème, avec recherche"),
            ("Entretien", "Brosses et filtre\u202f: quoi remplacer,", "et quand"),
            ("Historique", "Qui a lancé chaque nettoyage,", "sa carte et son trajet"),
        ),
        still=("Carte en direct, en 2D ou 3D", "Éditeur · Programmations", "Réglages · Entretien · Historique"),
    ),
}
