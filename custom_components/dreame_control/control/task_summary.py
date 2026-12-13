"""Résumé d'une fin de nettoyage (surface, durée, heure de fin).

Commun à la notification du téléphone (surface et durée) et à celle de Home Assistant
(heure de fin en plus : plusieurs « Nettoyage terminé » dans la cloche se distinguent).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

# Langues de l'interface.
TEXTS = {
    "en": ("{area} m² in {time} min", "Finished at {end}: {summary}."),
    "fr": ("{area} m² en {time} min", "Terminé à {end} : {summary}."),
    "de": ("{area} m² in {time} min", "Beendet um {end}: {summary}."),
    "es": ("{area} m² en {time} min", "Terminado a las {end}: {summary}."),
    "it": ("{area} m² in {time} min", "Terminato alle {end}: {summary}."),
    "nl": ("{area} m² in {time} min", "Klaar om {end}: {summary}."),
}
# Autres langues : sans mots, pour ne pas mêler l'anglais au titre traduit de la notification.
NEUTRAL = ("{area} m² · {time} min", "{end} · {summary}")


def _texts(language: str | None) -> tuple[str, str]:
    # Langue exacte, comme le titre de la notification (« es-419 » n'a pas de traduction :
    # titre en anglais, donc pas de ligne en espagnol) ; variantes de l'anglais : anglais.
    language = language or "en"
    if language in TEXTS:
        return TEXTS[language]
    return TEXTS["en"] if language.split("-")[0] == "en" else NEUTRAL


def _is_zero(value: Any) -> bool:
    """Valeur nulle (0, « 0 », « 0.0 ») ; une valeur absente ou illisible ne l'est pas."""
    try:
        return float(value) == 0
    except (TypeError, ValueError):
        return False


def is_false_start(area: Any, minutes: Any) -> bool:
    """Fin de tâche à 0 m² et 0 min : au départ d'un nettoyage, le robot renvoie encore un
    moment « tâche terminée », avec la surface et la durée remises à zéro."""
    return _is_zero(area) and _is_zero(minutes)


def area_time(language: str | None, area: Any, minutes: Any) -> str:
    """« 21 m² en 34 min » ; valeur inconnue : « ? »."""
    return _texts(language)[0].format(area="?" if area is None else area, time="?" if minutes is None else minutes)


def finished_line(language: str | None, area: Any, minutes: Any, end: datetime) -> str:
    """« Terminé à 15:43 : 21 m² en 34 min. » (heure locale de Home Assistant)."""
    return _texts(language)[1].format(end=end.strftime("%H:%M"), summary=area_time(language, area, minutes))
