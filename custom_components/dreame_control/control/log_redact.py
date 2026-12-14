"""Journal sans adresses de fichiers signées.

Le code amont journalise les adresses de téléchargement des cartes (avertissements quand un
téléchargement échoue, débogage) : leur partie après « ? » est une signature qui permet de
télécharger le plan du logement tant qu'elle est valable. Un filtre sur les journaux de ces
modules la retire (le reste du message est gardé), y compris dans les lignes que l'amont
ajouterait plus tard.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from ..const import DOMAIN

# Modules qui journalisent des adresses de fichiers (code amont).
LOGGERS = (f"custom_components.{DOMAIN}.dreame.map", f"custom_components.{DOMAIN}.dreame.protocol")
# Adresse suivie de paramètres (signature, jeton, date d'expiration…), complète ou sous la forme
# des erreurs de requests (« with url: /chemin?… »).
SIGNED = re.compile(r"(https?://[^\s?'\"<>]+|url: /[^\s?'\"<>]*)\?[^\s'\"<>)]*")


def _redact(text: str) -> str:
    return SIGNED.sub(r"\1?…", text)


def _clean(value: Any) -> Any:
    """Texte sans signatures ; autre valeur (erreur, dictionnaire…) contenant une adresse
    signée : son texte nettoyé."""
    if isinstance(value, str):
        return _redact(value)
    if isinstance(value, (dict, list, tuple, BaseException)) and "?" in (text := str(value)):
        cleaned = _redact(text)
        return cleaned if cleaned != text else value
    return value


class RedactSignedUrls(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _clean(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(_clean(arg) for arg in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: _clean(arg) for key, arg in record.args.items()}
        # Trace d'une erreur : formatée ici une fois, nettoyée (le formateur la reprend telle quelle).
        if record.exc_info and not record.exc_text:
            record.exc_text = _redact(logging.Formatter().formatException(record.exc_info))
        return True


def async_redact_signed_urls() -> None:
    """Pose le filtre une seule fois par module (rechargements de l'intégration compris)."""
    for name in LOGGERS:
        logger = logging.getLogger(name)
        if not any(isinstance(f, RedactSignedUrls) for f in logger.filters):
            logger.addFilter(RedactSignedUrls())
