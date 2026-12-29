"""Commandes vocales Assist : « Nettoie la cuisine », « Aspire le salon deux fois »…
(Zones de nettoyage nommées : assist_zones.py ; inscription des phrases : assist_setup.py.)

Les phrases sont enregistrées comme déclencheurs du gestionnaire de conversation
(même mécanisme que le déclencheur « phrase » des automatisations) : HA les traite avant
ses propres intentions et avant l'agent de conversation. Elles ne sont donc inscrites que
si elles peuvent servir : robot chargé et exposé à Assist (Paramètres → Assistants vocaux) ;
pièces connues de sa carte sélectionnée (un autre étage n'est pas nettoyable) ; « lance
l'aspirateur », « arrête », « à la base » seulement s'il est le seul aspirateur exposé. Toute
autre phrase reste à HA. Les noms de pièces sont comparés sans accents ni majuscules ;
jusqu'à trois pièces par phrase.
"""

from __future__ import annotations

import re
import unicodedata

from homeassistant.components.homeassistant.exposed_entities import async_should_expose
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Context, HomeAssistant

from ..const import DOMAIN, LOGGER
from .devices import loaded_coordinators, vacuum_entity_id
from .names import norm as _norm
from .room_names import room_name
from .ws_util import error_text

# Assistant de HA (réglages « exposé à Assist » des entités).
ASSISTANT = "conversation"

# Phrases de pièces : générées avec les noms des pièces connues (voir room_sentences). Un
# emplacement libre ({rooms}) interceptait toute phrase du même début (« nettoie la
# vaisselle », « clean the dishes ») et répondait « pièce introuvable » au lieu de la
# laisser aux autres intentions de HA ou à l'agent de conversation.
ROOM_VERBS = {"fr": "(nettoie|nettoyer|aspire|aspirer)", "en": "(clean|vacuum|mop)"}
ROOM_ARTICLES = {"fr": "[la pièce |dans la |dans le |la |le |les |l']", "en": "[the ]"}
ROOM_JOIN = {"fr": "[et|puis]", "en": "[and|then]"}
ROOM_REPEATS = {"fr": "[ (deux|2|trois|3) fois]", "en": "[ (twice|(two|2|three|3) times)]"}
# Jusqu'à trois pièces par phrase.
MAX_ROOMS = 3
# Seuls lettres (signes combinants compris : accents décomposés, thaï, devanagari…),
# chiffres, espaces, apostrophes, tirets et « _ » sont gardés dans les noms de pièces :
# tout autre caractère peut appartenir à la syntaxe des phrases de hassil (alternatives,
# options, listes, règles, « \ » d'échappement, « ; » de permutation) et une phrase
# invalide casserait TOUTES les commandes vocales de HA. « & » non plus : hassil ne le
# garde pas dans le texte reconnu. (Comparaison finale sur le nom normalisé.)
NAME_PUNCTUATION = " '’-_"


def _template_safe(name: str) -> str:
    """Nom de pièce utilisable tel quel dans une phrase hassil (voir NAME_PUNCTUATION)."""
    text = "".join(
        c if c.isalnum() or c in NAME_PUNCTUATION or unicodedata.category(c).startswith("M") else " "
        for c in unicodedata.normalize("NFC", name)
    )
    return re.sub(r"\s+", " ", text).strip()


START = ["(lance|démarre|démarrer|lancer) [l'|le ](aspirateur|robot)", "start [the ](vacuum|robot)"]
STOP = ["(arrête|stoppe|arrêter) [l'|le ](aspirateur|robot)", "stop [the ](vacuum|robot)"]
DOCK = [
    "(renvoie|ramène|renvoyer) [l'|le ](aspirateur|robot) [à la ]base",
    "[l'|le ](aspirateur|robot) à la base",
    # Tiret facultatif : la reconnaissance vocale l'omet souvent (« renvoie le à la base »).
    "(renvoie|ramène)(-| )le [à la ]base",
    # Pas de « send it home » : trop générique, il passerait avant les autres intentions.
    "send [the ](vacuum|robot) (home|to [the ]dock)",
]

REPEATS = {"deux": 2, "2": 2, "two": 2, "twice": 2, "trois": 3, "3": 3, "three": 3}
ANSWERS = {
    "fr": {
        "rooms": "C'est parti : {rooms}.",
        "unknown": "Je ne trouve pas la pièce « {text} ».",
        "start": "Nettoyage lancé.",
        "stop": "Aspirateur arrêté.",
        "dock": "Retour à la base.",
        "none": "Aucun aspirateur Dreame Control n'est disponible.",
        "offline": "L'aspirateur est injoignable : la commande n'est pas partie.",
        "several": "Il y a plusieurs aspirateurs : utilisez Home Assistant pour choisir lequel.",
        "failed": "L'aspirateur n'a pas pu exécuter la commande : {error}",
    },
    "en": {
        "rooms": "Starting: {rooms}.",
        "unknown": "I can't find the room “{text}”.",
        "start": "Cleaning started.",
        "stop": "Vacuum stopped.",
        "dock": "Going back to the dock.",
        "none": "No Dreame Control vacuum is available.",
        "offline": "The vacuum can't be reached: the command was not sent.",
        "several": "There are several vacuums: use Home Assistant to choose one.",
        "failed": "The vacuum could not run the command: {error}",
    },
}


def name_alternatives(names: set[str]) -> str | None:
    """Alternative hassil « (nom|variante|…) » des noms donnés ; aucun nom : None."""
    alternatives = set()
    for name in names:
        clean = _template_safe(name)
        # Nom tel qu'affiché, tirets dits comme des espaces (« chambre d'amis »), et sans
        # accents ni ponctuation (reconnaissance vocale qui les perd).
        variants = (clean, re.sub(r"\s+", " ", re.sub(r"[-_]", " ", clean)).strip(), _norm(clean))
        alternatives.update(v for v in variants if v)
    return "(" + "|".join(sorted(alternatives)) + ")" if alternatives else None


def room_sentences(names: set[str]) -> list[str]:
    """Phrases de nettoyage de pièces, limitées aux noms donnés (vide : aucune phrase)."""
    room = name_alternatives(names)
    if room is None:
        return []
    sentences = []
    for lang, verbs in ROOM_VERBS.items():
        one = f"{ROOM_ARTICLES[lang]}{room}"
        rooms = one
        for _ in range(MAX_ROOMS - 1):
            rooms = f"{one}[ {ROOM_JOIN[lang]} {rooms}]"
        sentences.append(f"{verbs} {rooms}{ROOM_REPEATS[lang]}")
    return sentences


# Verbes des phrases (toutes langues), retirés pour ne garder que les pièces.
VERB_PREFIX = re.compile(r"^(?:" + "|".join(verbs.strip("()") for verbs in ROOM_VERBS.values()) + r")\s+")


def rooms_text(sentence: str) -> str:
    """Phrase reconnue → partie « pièces » (le verbe retiré)."""
    return VERB_PREFIX.sub("", _norm(sentence))


def known_room_names(hass: HomeAssistant) -> set[str]:
    """Noms des pièces de la carte sélectionnée de chaque aspirateur Dreame Control (une
    pièce d'un autre étage n'est pas nettoyable : sa phrase reste aux autres intentions)."""
    names = set()
    for _vacuum, coordinator in _vacuum_coordinators(hass):
        names.update(r["name"] for r in _device_rooms(coordinator))
    return names


def exposed_vacuum(hass: HomeAssistant, entry_id: str) -> str | None:
    """Aspirateur du robot (entity_id), si l'utilisateur l'expose à Assist ; sinon None."""
    vacuum = vacuum_entity_id(hass, entry_id)
    return vacuum if vacuum and async_should_expose(hass, ASSISTANT, vacuum) else None


def _vacuum_coordinators(hass: HomeAssistant) -> list[tuple[str, object]]:
    """(entity_id de l'aspirateur, coordinateur) de chaque robot chargé et exposé à Assist."""
    return [
        (vacuum, coordinator)
        for entry_id, coordinator in loaded_coordinators(hass).items()
        if (vacuum := exposed_vacuum(hass, entry_id))
    ]


def only_vacuum(hass: HomeAssistant) -> str | None:
    """Aspirateur que désigne « l'aspirateur » : le nôtre, s'il est le seul exposé à Assist. Avec un
    autre, même d'une autre marque : None, Home Assistant ou son agent choisira."""
    vacuums = [v for v in hass.states.async_entity_ids("vacuum") if async_should_expose(hass, ASSISTANT, v)]
    ours = [vacuum for vacuum, _coordinator in _vacuum_coordinators(hass)]
    return ours[0] if len(ours) == 1 and set(vacuums) <= set(ours) else None


def _device_rooms(coordinator) -> list[dict]:
    """Pièces visibles de la carte sélectionnée du robot : [{"id", "name"}], et en plus
    ({"alias": True}) le nom anglais du pilote quand il diffère du nom affiché.

    Lues par l'identifiant de la carte (map_data_list), pas par son nom : deux étages de
    même nom (« Map 1 » par défaut, ou noms choisis identiques) s'écrasent dans l'attribut
    « rooms » de l'aspirateur, indexé par nom. Mêmes noms que cet attribut.
    """
    status = getattr(coordinator.device, "status", None)
    maps = getattr(status, "map_data_list", None) or {}
    selected = getattr(status, "selected_map", None)
    if selected is not None:
        data = maps.get(selected.map_id)
    else:
        data = next(iter(maps.values())) if len(maps) == 1 else None
    segments = getattr(data, "segments", None) or {}
    rooms = []
    for sid, segment in sorted(segments.items()):
        if getattr(segment, "visibility", None) is False:
            continue
        name = room_name(coordinator, segment, sid)
        rooms.append({"id": sid, "name": name})
        if segment.name and segment.name != name:
            rooms.append({"id": sid, "name": segment.name, "alias": True})
    return rooms


def _rooms_by_name(rooms) -> dict[str, tuple[int, str]]:
    """Pièces par nom normalisé : (id, nom affiché) ; noms ambigus exclus (« Chambre » deux
    fois, « Phòng bà » et « Phòng ba ») : on ne devine pas laquelle nettoyer. Le nom affiché
    d'une pièce passe avant le nom anglais (« alias ») d'une autre."""
    by_name: dict[str, tuple[int, str]] = {}
    ambiguous: set[str] = set()
    displayed = {_norm(r["name"]) for r in rooms or [] if r.get("name") and not r.get("alias")}
    for room in rooms or []:
        if not room.get("name"):
            continue
        key = _norm(room["name"])
        if room.get("alias") and key in displayed:
            continue
        if key in by_name and by_name[key][0] != room["id"]:
            # Deux pièces de même nom normalisé (« Chambre » deux fois, « Phòng bà » et
            # « Phòng ba ») : ne pas deviner laquelle nettoyer.
            ambiguous.add(key)
        by_name[key] = (room["id"], room["name"])
    return {k: v for k, v in by_name.items() if k not in ambiguous}


def _parse_rooms(text: str, split: bool = True, strip: bool = True) -> tuple[list[str], int]:
    """Pièces nommées et nombre de passages. `split=False` : la phrase entière est une
    seule pièce (« Salle de bain et WC » peut être le nom d'une pièce). `strip=False` :
    article initial gardé (« Le salon » peut être le nom d'une pièce)."""
    words = _norm(text)
    repeats = 1
    match = re.search(r"\b(\w+) fois\b|\b(\w+) times\b|\btwice\b", words)
    if match:
        word = match.group(1) or match.group(2) or "twice"
        repeats = REPEATS.get(word, 1)
        words = words[: match.start()].strip()
    parts = [p.strip() for p in re.split(r"\b(?:et|and|puis|then)\b|,", words) if p.strip()] if split else [words]
    cleaned = [re.sub(r"^(la piece|dans la|dans le|la|le|les|l|the|dans)\s+", "", p) if strip else p for p in parts]
    return [c for c in cleaned if c], repeats


def _match_rooms(by_name: dict[str, tuple[int, str]], candidates: list[tuple[list[str], int]]):
    """Première lecture de la phrase dont toutes les pièces existent : (pièces, passages)."""
    for names, repeats in candidates:
        found = [by_name[n] for n in names if n in by_name]
        if found and len(found) == len(names):
            return found, repeats
    # Pièces sans séparateur lisible (virgule perdue : « la cuisine, le salon » devient
    # « cuisine le salon ») : découpage selon les noms connus.
    for names, repeats in candidates:
        segmented = _segment(names[0], by_name) if len(names) == 1 else None
        if segmented:
            return [by_name[n] for n in segmented], repeats
    return None


# Mots possibles entre deux pièces (articles, liaisons).
FILLERS = {"la", "le", "les", "l", "the", "dans", "piece", "et", "puis", "and", "then"}


def _segment(words: str, by_name: dict[str, tuple[int, str]]) -> list[str] | None:
    """Suite de noms de pièces connus (le plus long d'abord), mots de liaison ignorés."""
    tokens = words.split()
    names = sorted(by_name, key=lambda n: -len(n.split()))
    found: list[str] = []
    i = 0
    while i < len(tokens):
        for name in names:
            parts = name.split()
            if parts and tokens[i : i + len(parts)] == parts:
                found.append(name)
                i += len(parts)
                break
        else:
            if tokens[i] not in FILLERS:
                return None
            i += 1
    return found or None


def unreachable(hass: HomeAssistant, entity_id: str) -> bool:
    """Aspirateur indisponible (robot hors ligne) : aucun ordre ne partirait."""
    state = hass.states.get(entity_id)
    return state is None or state.state == STATE_UNAVAILABLE


async def _call(
    hass: HomeAssistant, answers: dict[str, str], domain: str, service: str, data: dict, reply: str, context: Context | None = None
) -> str:
    # Robot injoignable : HA ignore l'action sur une entité indisponible, sans erreur.
    if unreachable(hass, data["entity_id"]):
        return answers["offline"]
    # Contexte de la personne qui parle : journal de bord, traces et droits (comme un clic).
    try:
        await hass.services.async_call(domain, service, data, blocking=True, context=context)
    except Exception as err:  # noqa: BLE001 - réponse vocale plutôt qu'une erreur muette
        LOGGER.warning("Dreame Control : commande vocale %s.%s en échec : %s", domain, service, err)
        return answers["failed"].format(error=error_text(err))
    return reply


async def rooms_reply(hass: HomeAssistant, text: str, answers: dict[str, str], context: Context | None = None) -> str:
    """Nettoyer les pièces nommées dans `text` ; réponse vocale.

    Plusieurs robots ont ces pièces (deux étages, deux robots) : on ne devine pas lequel.
    """
    vacuums = _vacuum_coordinators(hass)
    if not vacuums:
        return answers["none"]
    # D'abord la phrase entière comme une seule pièce (article compris, puis sans), puis
    # découpée (« et », « puis »…), enfin selon les noms connus.
    candidates = [_parse_rooms(text, split=False, strip=False), _parse_rooms(text, split=False), _parse_rooms(text)]
    matches = []
    for vacuum, coordinator in vacuums:
        # Carte sélectionnée lue sur l'appareil, par identifiant (voir _device_rooms).
        match = _match_rooms(_rooms_by_name(_device_rooms(coordinator)), candidates)
        if match:
            matches.append((vacuum, *match))
    if len(matches) > 1:
        return answers["several"]
    if not matches:
        return answers["unknown"].format(text=text)
    vacuum, found, repeats = matches[0]
    data = {"entity_id": vacuum, "segments": [i for i, _ in found], "repeats": repeats}
    reply = answers["rooms"].format(rooms=", ".join(n for _, n in found))
    return await _call(hass, answers, DOMAIN, "vacuum_clean_segment", data, reply, context)


async def order_reply(hass: HomeAssistant, service: str, reply: str, answers: dict[str, str], context: Context | None = None) -> str:
    """Lancer, arrêter ou renvoyer « l'aspirateur » ; réponse vocale (`reply` : clé de `answers`)."""
    vacuum = only_vacuum(hass)
    if vacuum is None:
        return answers["none"]
    return await _call(hass, answers, "vacuum", service, {"entity_id": vacuum}, answers[reply], context)
