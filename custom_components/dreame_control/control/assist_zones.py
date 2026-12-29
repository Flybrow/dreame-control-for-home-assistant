"""Commandes vocales des zones de nettoyage nommées : « Nettoie la zone canapé »,
« Clean the sofa zone twice ».

Le mot « zone » est obligatoire : une zone ne prend jamais une phrase de pièce ni une
autre intention de HA. Comme pour les pièces, les phrases ne reconnaissent que les noms
connus (réinscrites quand les zones changent) ; une zone par phrase.
"""

from __future__ import annotations

import re
from typing import Any

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from ..const import LOGGER
from .assist import ROOM_REPEATS, ROOM_VERBS, _parse_rooms, exposed_vacuum, name_alternatives, rooms_text
from .cleaning_zones import async_clean_zones, find_zone, iter_zones
from .devices import loaded_coordinators
from .local_map import get_local_map
from .ws_util import error_text

ZONE_ANSWERS = {
    "fr": {
        "zone": "C'est parti : zone {zone}.",
        "unknown": "Je ne trouve pas la zone « {text} ».",
        "zone_other_floor": "La zone {zone} est sur un autre étage que celui du robot.",
        "zone_floor_unknown": "Je ne sais pas à quel étage est l'aspirateur : rien n'a été lancé.",
        "zone_offline": "L'aspirateur est injoignable : rien n'a été lancé.",
        "several": "Plusieurs aspirateurs ont une zone de ce nom : utilisez Home Assistant pour choisir lequel.",
        "failed": "L'aspirateur n'a pas pu exécuter la commande : {error}",
    },
    "en": {
        "zone": "Starting: {zone} zone.",
        "unknown": "I can't find the zone “{text}”.",
        "zone_other_floor": "The {zone} zone is on another floor than the robot's.",
        "zone_floor_unknown": "I don't know which floor the vacuum is on: nothing was started.",
        "zone_offline": "The vacuum can't be reached: nothing was started.",
        "several": "Several vacuums have a zone with this name: use Home Assistant to choose one.",
        "failed": "The vacuum could not run the command: {error}",
    },
}


def _short_name(name: str) -> str:
    """Nom sans le mot « zone » qui le commence ou le finit : « Zone repas » se dit « la zone
    repas », « Play zone » se dit « the play zone »."""
    return re.sub(r"^zone\b[\s_-]*|[\s_-]*\bzone$", "", name.strip(), count=1, flags=re.IGNORECASE)


def zone_sentences(names: set[str]) -> list[str]:
    """Phrases de nettoyage de zones, limitées aux noms donnés (vide : aucune phrase)."""
    zone = name_alternatives(names | {_short_name(n) for n in names})
    if zone is None:
        return []
    return [
        f"{ROOM_VERBS['fr']} [la ]zone {zone}{ROOM_REPEATS['fr']}",
        f"{ROOM_VERBS['en']} [the ]zone {zone}{ROOM_REPEATS['en']}",
        f"{ROOM_VERBS['en']} [the ]{zone} zone{ROOM_REPEATS['en']}",
    ]


def zone_request(sentence: str) -> tuple[list[str], int]:
    """Phrase reconnue → (noms de zone possibles, normalisés, le plus probable d'abord ; passages)."""
    names, repeats = _parse_rooms(rooms_text(sentence), split=False, strip=False)
    words = re.sub(r"^(?:la|the) (?=.*\bzone\b)", "", names[0] if names else "", count=1)
    # « la zone X » ou « the X zone » : un seul « zone » retiré (le nom peut en contenir un) ;
    # à défaut, le mot fait partie du nom (« Zone repas »).
    short = words[len("zone ") :] if words.startswith("zone ") else words.removesuffix(" zone")
    return list(dict.fromkeys([short.strip(), words.strip()])), repeats


async def _device_floors(hass: HomeAssistant) -> dict[str, dict[str, dict[str, Any]]]:
    """Zones de chaque robot chargé et exposé à Assist, par étage."""
    robots = [entry_id for entry_id in loaded_coordinators(hass) if exposed_vacuum(hass, entry_id)]
    return {entry_id: await get_local_map(hass, entry_id).async_floors() for entry_id in robots}


async def known_zone_names(hass: HomeAssistant) -> set[str]:
    return {z["name"] for floors in (await _device_floors(hass)).values() for _floor, z in iter_zones(floors)}


async def zones_reply(hass: HomeAssistant, sentence: str, answers: dict[str, str], context: Context | None = None) -> str:
    names, repeats = zone_request(sentence)
    devices = (await _device_floors(hass)).items()
    found: list[tuple[str, tuple[int, dict[str, Any]]]] = []
    for name in names:
        found = [(entry_id, match) for entry_id, floors in devices if (match := find_zone(floors, name))]
        if found:
            break
    if not found:
        return answers["unknown"].format(text=names[0])
    if len(found) > 1:
        return answers["several"]
    entry_id, (_floor, zone) = found[0]
    try:
        await async_clean_zones(hass, entry_id, [zone["name"]], repeats, context)
    except ServiceValidationError as err:
        reason = answers.get(err.translation_key or "", answers["failed"])
        return reason.format(zone=zone["name"], error=error_text(err))
    except Exception as err:  # noqa: BLE001 - réponse vocale plutôt qu'une erreur muette
        LOGGER.warning("Dreame Control : commande vocale de zone en échec : %s", err)
        return answers["failed"].format(error=error_text(err))
    return answers["zone"].format(zone=zone["name"])
