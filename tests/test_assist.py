"""Phrases Assist : lecture, et réponses aux commandes de pièces et de zones."""

import os

import pytest

from custom_components.dreame_control.control.assist import _norm, _parse_rooms, _rooms_by_name

from tests.helpers import loaded_robot, robot_with_rooms, translated


def test_norm_removes_accents_and_case():
    assert _norm("Séjour") == "sejour"
    assert _norm("Salle à manger") == "salle a manger"


def test_rooms_and_repeats_fr():
    assert _parse_rooms("la cuisine et le séjour deux fois") == (["cuisine", "sejour"], 2)
    assert _parse_rooms("la cuisine") == (["cuisine"], 1)


def test_rooms_en():
    assert _parse_rooms("the kitchen and the living room twice") == (["kitchen", "living room"], 2)


def test_norm_collapses_spaces():
    assert _norm("  Salle   de  bain ") == "salle de bain"


def test_norm_keeps_non_latin_letters():
    assert _norm("厨房") == "厨房"
    assert _norm("Кухня") == "кухня"


def test_whole_phrase_kept_for_room_names_with_and():
    assert _parse_rooms("la salle de bain et WC", split=False) == (["salle de bain et wc"], 1)
    assert _parse_rooms("la salle de bain et WC") == (["salle de bain", "wc"], 1)


async def test_rooms_reply_found_several_none(hass):
    from unittest.mock import patch

    from tests.ha_tools import async_mock_service

    from custom_components.dreame_control.control import assist

    answers = assist.ANSWERS["fr"]
    calls = async_mock_service(hass, "dreame_control", "vacuum_clean_segment")
    a, b = ("vacuum.a", robot_with_rooms({4: "Cuisine"})), ("vacuum.b", robot_with_rooms({1: "Salon"}))
    for vacuum in ("vacuum.a", "vacuum.b"):
        hass.states.async_set(vacuum, "docked")
    with patch.object(assist, "_vacuum_coordinators", return_value=[a, b]):
        assert await assist.rooms_reply(hass, "la cuisine deux fois", answers) == answers["rooms"].format(rooms="Cuisine")
    assert calls[0].data == {"entity_id": "vacuum.a", "segments": [4], "repeats": 2}
    # Contexte de la personne qui parle transmis (journal de bord, droits).
    from homeassistant.core import Context

    spoken = Context(user_id="u1")
    with patch.object(assist, "_vacuum_coordinators", return_value=[a]):
        await assist.rooms_reply(hass, "la cuisine", answers, spoken)
    assert calls[-1].context is spoken
    # Deux robots avec une « Cuisine » : on ne devine pas lequel.
    with patch.object(assist, "_vacuum_coordinators", return_value=[a, ("vacuum.b", robot_with_rooms({4: "Cuisine"}))]):
        assert await assist.rooms_reply(hass, "la cuisine", answers) == answers["several"]
    with patch.object(assist, "_vacuum_coordinators", return_value=[]):
        assert await assist.rooms_reply(hass, "la cuisine", answers) == answers["none"]
    with patch.object(assist, "_vacuum_coordinators", return_value=[a]):
        assert await assist.rooms_reply(hass, "la vaisselle", answers) == answers["unknown"].format(text="la vaisselle")
    assert len(calls) == 2


async def test_rooms_read_by_map_id_not_by_map_name(hass):
    # Deux étages portant le même nom (« Map 1 » par défaut) s'écrasent dans l'attribut
    # « rooms » de l'aspirateur (indexé par nom) : les pièces sont lues par l'identifiant
    # de la carte sélectionnée. Pièce d'un autre étage : ni reconnue ni nettoyée.
    from unittest.mock import patch

    from tests.ha_tools import async_mock_service

    from custom_components.dreame_control.control import assist

    answers = assist.ANSWERS["fr"]
    calls = async_mock_service(hass, "dreame_control", "vacuum_clean_segment")
    hass.states.async_set("vacuum.a", "docked")
    device = robot_with_rooms({4: "Cuisine"}, other={4: "Chambre", 6: "Bureau"})
    with patch.object(assist, "_vacuum_coordinators", return_value=[("vacuum.a", device)]):
        assert await assist.rooms_reply(hass, "le bureau", answers) == answers["unknown"].format(text="le bureau")
        assert assist.known_room_names(hass) == {"Cuisine"}
        device.status.selected_map.map_id = 5
        assert await assist.rooms_reply(hass, "le bureau", answers) == answers["rooms"].format(rooms="Bureau")
        assert assist.known_room_names(hass) == {"Chambre", "Bureau"}
    assert [c.data["segments"] for c in calls] == [[6]]


def _recognizer(sentences):
    """Reconnaissance comme le gestionnaire de conversation de HA : vraies phrases, vrai hassil,
    et toute liste {…} traitée en emplacement libre (comme HA le fait pour les déclencheurs)."""
    if os.environ.get("CI"):
        import hassil  # le CI doit exécuter ce test (hassil installé par validate.yml)
    else:
        hassil = pytest.importorskip("hassil")
    from hassil.expression import ListReference, Sequence
    from hassil.intents import WildcardSlotList

    intents = hassil.Intents.from_dict({"language": "fr", "intents": {"t": {"data": [{"sentences": sentences}]}}})

    def lists(expression, found):
        if isinstance(expression, ListReference):
            found.add(expression.list_name)
        elif isinstance(expression, Sequence):
            for item in expression.items:
                lists(item, found)

    names: set[str] = set()
    for intent in intents.intents.values():
        for data in intent.data:
            for sentence in data.sentences:
                lists(sentence.expression, names)
    for name in names:
        intents.slot_lists[name] = WildcardSlotList(name)
    return lambda text: hassil.recognize(text, intents) is not None


def test_room_sentences_only_catch_known_rooms():
    from custom_components.dreame_control.control.assist import room_sentences

    matches = _recognizer(room_sentences({"Cuisine", "Séjour", "Living room", "Salle de bain (RDC)"}))
    for text in (
        "nettoie la cuisine",
        "Aspire le séjour et la cuisine deux fois",
        "nettoie la cuisine, le séjour",
        "nettoie sejour",
        "nettoie la salle de bain rdc",
        "clean the living room twice",
    ):
        assert matches(text), text
    # Phrases sans rapport : laissées aux autres intentions de HA ou à l'agent.
    for text in ("nettoie la vaisselle", "clean the dishes", "nettoie la cuisine et la vaisselle", "lave la vaisselle"):
        assert not matches(text), text


def test_room_names_with_template_characters_compile():
    r"""Un « \ » (échappement de hassil) ou un « ; » dans un nom de pièce cassait la
    compilation, donc toutes les commandes vocales de HA ; « & » n'était pas reconnu."""
    from custom_components.dreame_control.control.assist import room_sentences
    from custom_components.dreame_control.control.assist_setup import sentences_compile

    # « étage\ » est trié en dernier : son « \ » échappait la parenthèse fermante.
    sentences = room_sentences({"Bureau\\", "Bain & WC", "Cave; garage", "Entrée|nord", "L'atelier-1", "étage\\"})
    assert sentences_compile(sentences)
    matches = _recognizer(sentences)
    for text in (
        "nettoie le bureau",
        "nettoie bain wc",
        "nettoie la cave garage",
        "nettoie entrée nord",
        "nettoie l'atelier-1",
        "nettoie l'étage",
    ):
        assert matches(text), text


def test_room_names_with_combining_marks_and_hyphens():
    """Signes combinants (thaï, devanagari, accents décomposés) gardés dans le nom ; tiret
    dit comme une espace. Avant, le nom était coupé et la pièce n'était plus reconnue."""
    from custom_components.dreame_control.control.assist import _match_rooms, _parse_rooms, room_sentences, rooms_text

    names = {"ห้องนอน", "गृह", "Séjour", "Chambre-d'amis"}
    matches = _recognizer(room_sentences(names))
    for text in ("nettoie ห้องนอน", "nettoie गृह", "aspire le séjour", "nettoie la chambre d'amis", "nettoie chambre-d'amis"):
        assert matches(text), text
    # La comparaison finale (même chemin qu'à l'exécution) retrouve la pièce reconnue.
    by_name = _rooms_by_name([{"id": i, "name": n} for i, n in enumerate(sorted(names))])
    for text, expected in (
        ("aspire le séjour", "Séjour"),
        ("nettoie la chambre d'amis", "Chambre-d'amis"),
        ("nettoie ห้องนอน", "ห้องนอน"),
        ("nettoie गृह", "गृह"),
    ):
        words = rooms_text(text)
        candidates = [_parse_rooms(words, split=False, strip=False), _parse_rooms(words, split=False), _parse_rooms(words)]
        found = _match_rooms(by_name, candidates)
        assert found and [r[1] for r in found[0]] == [expected], (text, found)

def test_rooms_with_same_normalized_name_are_not_guessed():
    # « Phòng bà » et « Phòng ba » ont la même forme normalisée : l'une des deux était
    # nettoyée au hasard (la dernière) ; maintenant aucune, les autres restent reconnues.
    by_name = _rooms_by_name([{"id": 1, "name": "Phòng bà"}, {"id": 2, "name": "Phòng ba"}, {"id": 3, "name": "Cuisine"}])
    assert "phong ba" not in by_name
    assert by_name["cuisine"] == (3, "Cuisine")


def test_invalid_sentences_are_not_registered(caplog):
    from custom_components.dreame_control.control.assist_setup import sentences_compile

    pytest.importorskip("hassil")
    assert not sentences_compile([r"nettoie (cuisine|bureau\)"])
    # L'erreur de hassil cite la phrase : le nom des pièces n'a pas à finir dans le journal.
    assert "Assist sentences skipped" in caplog.text
    assert "bureau" not in caplog.text


def test_no_room_sentence_without_known_rooms():
    from custom_components.dreame_control.control.assist import room_sentences

    assert room_sentences(set()) == []
    assert room_sentences({"()"}) == []


def test_room_list_without_readable_separator():
    from custom_components.dreame_control.control.assist import _match_rooms, _parse_rooms, rooms_text

    by_name = _rooms_by_name([{"id": 1, "name": "Cuisine"}, {"id": 3, "name": "Le salon"}])
    for text, expected in (
        # Virgule perdue par la normalisation : découpage selon les noms connus.
        ("nettoie la cuisine, le salon deux fois", ([(1, "Cuisine"), (3, "Le salon")], 2)),
        # Article qui fait partie du nom.
        ("nettoie le salon", ([(3, "Le salon")], 1)),
        ("nettoie la cuisine zz", None),
    ):
        words = rooms_text(text)
        candidates = [_parse_rooms(words, split=False, strip=False), _parse_rooms(words, split=False), _parse_rooms(words)]
        assert _match_rooms(by_name, candidates) == expected, text


def test_documented_dock_sentences_are_recognised():
    # Le README annonce « renvoie-le à la base » et « send the vacuum home » : reconnues,
    # avec ou sans tiret (la reconnaissance vocale l'omet). « send it home » est trop
    # générique (il passerait avant les autres intentions de HA) : non reconnu.
    from custom_components.dreame_control.control.assist import DOCK, START, STOP
    from custom_components.dreame_control.control.assist_setup import sentences_compile

    assert sentences_compile(DOCK + START + STOP)
    matches = _recognizer(DOCK)
    for text in (
        "renvoie-le à la base",
        "renvoie le à la base",
        "ramène-le à la base",
        "send the vacuum home",
        "send the robot to the dock",
        "renvoie l'aspirateur à la base",
    ):
        assert matches(text), text
    for text in ("send it to me", "renvoie-le", "send the email home", "send it home"):
        assert not matches(text), text


def test_every_sentence_verb_is_stripped():
    """VERB_PREFIX est dérivé de ROOM_VERBS : chaque verbe de chaque langue laisse les pièces seules."""
    from custom_components.dreame_control.control import assist

    for verbs in assist.ROOM_VERBS.values():
        for verb in verbs.strip("()").split("|"):
            assert assist.rooms_text(f"{verb} cuisine") == "cuisine", verb


def test_zone_sentences_need_the_word_zone():
    from custom_components.dreame_control.control.assist_zones import zone_request, zone_sentences

    matches = _recognizer(zone_sentences({"Canapé", "Table à manger", "Sofa"}))
    for text in ("nettoie la zone canapé", "aspire zone table a manger deux fois", "clean the sofa zone", "vacuum the zone sofa twice"):
        assert matches(text), text
    # Sans « zone » : phrase de pièce ou autre intention, jamais une zone.
    for text in ("nettoie le canapé", "clean the sofa", "nettoie la zone cuisine"):
        assert not matches(text), text
    assert zone_request("Nettoie la zone Table à manger deux fois") == (["table a manger", "zone table a manger"], 2)
    assert zone_request("clean the sofa zone") == (["sofa", "sofa zone"], 1)
    assert zone_request("vacuum zone sofa three times") == (["sofa", "zone sofa"], 3)
    # Nom qui contient lui-même « zone » : un seul « zone » retiré.
    assert zone_request("nettoie la zone grande zone")[0][0] == "grande zone"
    assert zone_request("clean the zone play zone twice") == (["play zone", "zone play zone"], 2)
    assert zone_request("clean the play zone zone")[0][0] == "play zone"
    assert zone_sentences(set()) == []


async def test_zone_named_with_the_word_zone(hass, monkeypatch):
    """« Zone repas » se dit « la zone repas » (pas « la zone zone repas »), « Play zone » « the
    play zone » ; une zone « Repas » passe avant."""
    from types import SimpleNamespace

    from custom_components.dreame_control.control import assist_zones

    names = {"Zone repas", "Play zone", "Zones du haut"}
    matches = _recognizer(assist_zones.zone_sentences(names))
    said = {
        "nettoie la zone repas": "Zone repas",
        "nettoie la zone zone repas": "Zone repas",
        "aspire zone repas deux fois": "Zone repas",
        "clean the play zone": "Play zone",
        "clean the play zone twice": "Play zone",
        "nettoie la zone zones du haut": "Zones du haut",
    }
    floors = {"3": {"zones": [{"id": f"a1b2c{i}", "name": n} for i, n in enumerate(sorted(names))]}}
    cleaned = []

    async def clean(_hass, _entry_id, zones, _repeats=1, _context=None):
        cleaned.extend(zones)

    monkeypatch.setattr(assist_zones, "loaded_coordinators", lambda _hass: {"e1": None})
    monkeypatch.setattr(assist_zones, "exposed_vacuum", lambda _hass, _entry_id: "vacuum.robot")
    monkeypatch.setattr(assist_zones, "get_local_map", lambda _hass, _entry: SimpleNamespace(async_floors=lambda: _value(floors)))
    monkeypatch.setattr(assist_zones, "async_clean_zones", clean)
    fr = assist_zones.ZONE_ANSWERS["fr"]
    for text in said:
        assert matches(text), text
        await assist_zones.zones_reply(hass, text, fr)
    assert cleaned == list(said.values())
    assert not matches("nettoie le repas")
    floors["3"]["zones"].append({"id": "f0f0f0", "name": "Repas"})
    await assist_zones.zones_reply(hass, "nettoie la zone repas", fr)
    assert cleaned[-1] == "Repas"


async def test_zones_reply_cleans_the_named_zone(hass):
    from types import SimpleNamespace
    from unittest.mock import patch

    from homeassistant.exceptions import ServiceValidationError

    from custom_components.dreame_control.control import assist_zones

    floors = {"e1": {"3": {"zones": [{"id": "a1b2c3", "name": "Canapé"}]}}, "e2": {"1": {"zones": [{"id": "d4e5f6", "name": "Bureau"}]}}}
    calls = []
    contexts = []
    hidden = set()

    async def clean(_hass, entry_id, names, repeats=1, context=None):
        calls.append((entry_id, names, repeats))
        contexts.append(context)
        if names == ["Bureau"]:
            raise ServiceValidationError(translation_domain="dreame_control", translation_key="zone_other_floor")
        return names

    local = lambda _hass, entry_id: SimpleNamespace(async_floors=lambda: _value(floors[entry_id]))  # noqa: E731
    fr = assist_zones.ZONE_ANSWERS["fr"]
    with (
        patch.object(assist_zones, "loaded_coordinators", return_value={"e1": None, "e2": None}),
        patch.object(assist_zones, "exposed_vacuum", lambda _hass, entry_id: entry_id not in hidden and "vacuum.robot"),
        patch.object(assist_zones, "get_local_map", local),
        patch.object(assist_zones, "async_clean_zones", clean),
    ):
        assert await assist_zones.zones_reply(hass, "nettoie la zone canape deux fois", fr) == "C'est parti : zone Canapé."
        assert calls == [("e1", ["Canapé"], 2)]
        from homeassistant.core import Context

        spoken = Context(user_id="u1")
        await assist_zones.zones_reply(hass, "nettoie la zone canape", fr, spoken)
        assert contexts[-1] is spoken
        assert await assist_zones.zones_reply(hass, "nettoie la zone bureau", fr) == "La zone Bureau est sur un autre étage que celui du robot."
        assert await assist_zones.zones_reply(hass, "nettoie la zone cuisine", fr) == "Je ne trouve pas la zone « cuisine »."
        floors["e2"]["1"]["zones"].append({"id": "f0f0f0", "name": "Canape"})
        assert await assist_zones.zones_reply(hass, "nettoie la zone canapé", fr) == fr["several"]
        assert await assist_zones.known_zone_names(hass) == {"Canapé", "Bureau", "Canape"}
        # Robot retiré des entités exposées à Assist : ses zones ne sont plus proposées.
        hidden.add("e2")
        assert await assist_zones.known_zone_names(hass) == {"Canapé"}


async def _value(value):
    return value


async def test_known_rooms_read_from_loaded_devices(hass):
    """Pièces connues = celles de l'étage sélectionné des aspirateurs chargés (pas d'un autre étage)."""
    from homeassistant.components.homeassistant.exposed_entities import async_expose_entity
    from homeassistant.setup import async_setup_component

    from custom_components.dreame_control.control import assist

    assert await async_setup_component(hass, "homeassistant", {})
    loaded_robot(hass, robot_with_rooms({1: "Cuisine", 2: "Séjour"}, other={7: "Grenier"}))
    assert assist.known_room_names(hass) == {"Cuisine", "Séjour"}
    # Retiré des entités exposées à Assist : la voix ne le connaît plus.
    async_expose_entity(hass, assist.ASSISTANT, "vacuum.robot", False)
    assert assist.known_room_names(hass) == set()


def test_rooms_without_selected_map():
    """Étage sélectionné inconnu : la seule carte s'il n'y en a qu'une ; plusieurs : aucune
    (on ne devine pas l'étage), et une pièce masquée n'est jamais proposée."""
    from custom_components.dreame_control.control.assist import _device_rooms

    one = robot_with_rooms({1: "Cuisine", 2: "Séjour"}, selected=None)
    one.status.map_data_list[3].segments[2].visibility = False
    assert _device_rooms(one) == [{"id": 1, "name": "Cuisine"}]
    two = robot_with_rooms({1: "Cuisine"}, selected=None, other={5: "Bureau"})
    assert _device_rooms(two) == []


def test_room_without_name_is_skipped():
    assert _rooms_by_name([{"id": 1, "name": ""}, {"id": 2, "name": None}, {"id": 3, "name": "Cuisine"}]) == {"cuisine": (3, "Cuisine")}


async def test_failed_room_cleaning_is_answered_and_logged(hass, caplog):
    """Le robot refuse : réponse vocale avec le motif (pas un silence) et avertissement."""
    from unittest.mock import patch

    from homeassistant.exceptions import HomeAssistantError

    from custom_components.dreame_control.const import DOMAIN
    from custom_components.dreame_control.control import assist

    async def refuse(call):
        raise HomeAssistantError("robot injoignable")

    hass.services.async_register(DOMAIN, "vacuum_clean_segment", refuse)
    hass.states.async_set("vacuum.a", "docked")
    with patch.object(assist, "_vacuum_coordinators", return_value=[("vacuum.a", robot_with_rooms({4: "Cuisine"}))]):
        reply = await assist.rooms_reply(hass, "la cuisine", assist.ANSWERS["fr"])
    assert reply == "L'aspirateur n'a pas pu exécuter la commande : robot injoignable"
    assert "Voice command dreame_control.vacuum_clean_segment failed" in caplog.text


async def test_zone_cleaning_failures_are_answered(hass, caplog):
    """Zone refusée pour un autre motif que l'étage, ou erreur inattendue : réponse vocale
    « n'a pas pu » avec le motif ; l'erreur inattendue est journalisée."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from homeassistant.exceptions import ServiceValidationError

    from custom_components.dreame_control.control import assist_zones

    floors = {"e1": {"3": {"zones": [{"id": "a1b2c3", "name": "Canapé"}]}}}
    errors = [
        ServiceValidationError("aspirateur introuvable", translation_domain="dreame_control", translation_key="zone_no_vacuum"),
        RuntimeError("cloud injoignable"),
    ]

    async def clean(*_args, **_kwargs):
        raise errors.pop(0)

    fr = assist_zones.ZONE_ANSWERS["fr"]
    with (
        patch.object(assist_zones, "loaded_coordinators", return_value={"e1": None}),
        patch.object(assist_zones, "exposed_vacuum", return_value="vacuum.robot"),
        patch.object(assist_zones, "get_local_map", lambda _hass, entry_id: SimpleNamespace(async_floors=lambda: _value(floors[entry_id]))),
        patch.object(assist_zones, "async_clean_zones", clean),
    ):
        first = await assist_zones.zones_reply(hass, "nettoie la zone canapé", fr)
        # Motif traduit par HA (texte selon la version) : présent, pas seulement le début.
        prefix = "L'aspirateur n'a pas pu exécuter la commande : "
        assert first.startswith(prefix) and first[len(prefix) :].strip()
        assert "Traceback" not in caplog.text
        second = await assist_zones.zones_reply(hass, "nettoie la zone canapé", fr)
    assert second == "L'aspirateur n'a pas pu exécuter la commande : cloud injoignable"
    assert "Voice command for a cleaning zone failed: cloud injoignable" in caplog.text


def test_zone_request_without_the_word_zone():
    from custom_components.dreame_control.control.assist_zones import zone_request

    assert zone_request("nettoie canapé") == (["canape"], 1)


# --- Noms affichés ------------------------------------------------------------------------


def _typed_rooms(language="fr"):
    """Coordinateur aux vraies traductions et vraies pièces : deux choisies dans la liste de
    l'appli (« Cuisine », « Séjour » : relevé réel d'un D10 Plus), une nommée, une sans nom."""
    from types import SimpleNamespace

    from custom_components.dreame_control.dreame.types import Segment

    segments = {
        1: Segment(1, 0, 0, 10, 10, 5, 5, type=4),
        2: Segment(2, 0, 0, 10, 10, 5, 5, type=1),
        3: Segment(3, 0, 0, 10, 10, 5, 5, type=0, custom_name="Chambre Léa"),
        4: Segment(4, 0, 0, 10, 10, 5, 5, type=0),
    }
    status = SimpleNamespace(map_data_list={3: SimpleNamespace(segments=segments)}, selected_map=SimpleNamespace(map_id=3))
    return translated(SimpleNamespace(device=SimpleNamespace(status=status)), language)


async def test_rooms_are_known_by_the_name_displayed(hass):
    """« Nettoie la cuisine » : une pièce choisie dans la liste de l'appli s'appelle « Kitchen »
    dans le pilote, et « Cuisine » partout ailleurs. Seul le nom anglais était reconnu."""
    from unittest.mock import patch

    from tests.ha_tools import async_mock_service

    from custom_components.dreame_control.control import assist

    hass.states.async_set("vacuum.robot", "docked")
    calls = async_mock_service(hass, "dreame_control", "vacuum_clean_segment")
    fr = assist.ANSWERS["fr"]
    with patch.object(assist, "_vacuum_coordinators", return_value=[("vacuum.robot", _typed_rooms())]):
        matches = _recognizer(assist.room_sentences(assist.known_room_names(hass)))
        said = {"nettoie la cuisine": 1, "aspire le séjour": 2, "nettoie la chambre léa": 3, "nettoie la pièce 4": 4, "clean the kitchen": 1}
        for text, room in said.items():
            assert matches(text), text
            reply = await assist.rooms_reply(hass, assist.rooms_text(text), fr)
            assert reply.startswith("C'est parti"), text
            assert calls[-1].data["segments"] == [room], text
        assert await assist.rooms_reply(hass, "la cuisine", fr) == "C'est parti : Cuisine."


def test_displayed_name_wins_over_the_name_of_another_room():
    # Pièce nommée « Kitchen » à la main, et cuisine choisie dans la liste (« Kitchen » dans le
    # pilote) : le nom affiché désigne la première, « cuisine » la seconde.
    rooms = [{"id": 1, "name": "Cuisine"}, {"id": 1, "name": "Kitchen", "alias": True}, {"id": 2, "name": "Kitchen"}]
    assert _rooms_by_name(rooms) == {"cuisine": (1, "Cuisine"), "kitchen": (2, "Kitchen")}
    # Deux pièces de même nom affiché (« Bureau ») : le nom anglais les distingue encore.
    rooms = [{"id": 1, "name": "Bureau"}, {"id": 1, "name": "Study", "alias": True}, {"id": 2, "name": "Bureau"}, {"id": 2, "name": "Office", "alias": True}]
    assert _rooms_by_name(rooms) == {"study": (1, "Study"), "office": (2, "Office")}
