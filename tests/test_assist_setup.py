"""Phrases Assist inscrites auprès du gestionnaire de conversation : lesquelles, et quand."""

import asyncio
import sys
import threading
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import pytest

from homeassistant.components.homeassistant.exposed_entities import async_expose_entity
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import assist, assist_setup, assist_zones
from custom_components.dreame_control.control.local_map import SIGNAL_ANY_UPDATED, get_local_map

from tests.helpers import loaded_robot, robot_with_rooms


class Conversation:
    """Gestionnaire de conversation factice (le vrai exige les textes de toutes les intentions de HA) :
    garde les phrases inscrites et ce qui y répond."""

    def __init__(self):
        self.handlers = {}
        self.registrations = 0

    def register_trigger(self, sentences, callback):
        key = tuple(sentences)
        assert key not in self.handlers
        self.handlers[key] = callback
        self.registrations += 1
        return lambda: self.handlers.pop(key)

    def _of(self, wanted):
        return [handler for sentences, handler in self.handlers.items() if wanted(sentences)]

    @property
    def general(self):
        """« Lance l'aspirateur », « arrête », « à la base » : inscrites ou non."""
        found = [tuple(s) in self.handlers for s in (assist.START, assist.STOP, assist.DOCK)]
        assert len(set(found)) == 1
        return found[0]

    def rooms(self, name):
        return self._of(lambda sentences: any(name in s and "zone" not in s for s in sentences))

    def zones(self, name):
        return self._of(lambda sentences: any(name in s and "zone" in s for s in sentences))

    async def say(self, text, language="fr", context=None):
        """Réponse de la première phrase inscrite que HA reconnaît."""
        import hassil

        for sentences, handler in list(self.handlers.items()):
            intents = hassil.Intents.from_dict({"language": language, "intents": {"t": {"data": [{"sentences": list(sentences)}]}}})
            if hassil.recognize(text, intents) is not None:
                return await handler(SimpleNamespace(text=text, language=language, context=context), None)
        return None


@pytest.fixture
async def conversation(hass):
    """Assistant vocal de Home Assistant chargé, avec les réglages « exposé à Assist »."""
    assert await async_setup_component(hass, "homeassistant", {})
    hass.config.components.add("conversation")
    fake = Conversation()
    package = ModuleType("homeassistant.components.conversation")
    module = ModuleType("homeassistant.components.conversation.agent_manager")
    module.get_agent_manager = lambda _hass: fake
    package.agent_manager = module
    with patch.dict(sys.modules, {package.__name__: package, module.__name__: module}):
        yield fake


async def _setup(hass):
    unregister = assist_setup.async_setup_assist(hass)
    await hass.async_block_till_done()
    return unregister


async def _add_zone(hass, entry, name):
    floors = {"3": {"zones": [{"id": "a1b2c3", "name": name, "x0": 0, "y0": 0, "x1": 900, "y1": 900}]}}
    local = get_local_map(hass, entry.entry_id)
    with patch.object(type(local), "async_floors", return_value=floors):
        async_dispatcher_send(hass, SIGNAL_ANY_UPDATED)
        await hass.async_block_till_done()
        yield


async def test_nothing_without_a_voice_assistant(hass):
    """Home Assistant sans « conversation » : rien à inscrire, et rien d'importé pour rien."""
    loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
    with patch.dict(sys.modules, {"homeassistant.components.conversation": None}):
        assert assist_setup.async_setup_assist(hass) is None


async def test_general_orders(hass, conversation):
    """« Lance l'aspirateur » : envoyé à notre robot, avec le contexte de la personne qui parle."""
    calls = {s: async_mock_service(hass, "vacuum", s) for s in ("start", "stop", "return_to_base")}
    loaded_robot(hass, robot_with_rooms({}))
    unregister = await _setup(hass)
    spoken = Context(user_id="u1")
    assert await conversation.say("lance l'aspirateur", context=spoken) == "Nettoyage lancé."
    assert await conversation.say("stop the robot", language="en") == "Vacuum stopped."
    assert await conversation.say("renvoie-le à la base", language="fr-FR") == "Retour à la base."
    assert {s: [c.data for c in found] for s, found in calls.items()} == dict.fromkeys(calls, [{"entity_id": "vacuum.robot"}])
    assert calls["start"][0].context is spoken
    unregister()
    assert conversation.handlers == {}


@pytest.mark.parametrize("exposed", [True, False])
async def test_vacuum_of_another_brand(hass, conversation, exposed):
    """« L'aspirateur » peut en désigner un autre, exposé à Assist : la phrase reste à Home
    Assistant. Elle était prise par Dreame Control, qui répondait qu'il y en a plusieurs."""
    async_mock_service(hass, "vacuum", "start")
    loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
    async_expose_entity(hass, assist.ASSISTANT, "vacuum.autre_marque", exposed)
    unregister = await _setup(hass)
    assert conversation.general
    hass.states.async_set("vacuum.autre_marque", "docked")
    await hass.async_block_till_done()
    assert conversation.general is not exposed
    # Les pièces, elles, sont celles de notre robot.
    assert conversation.rooms("Cuisine")
    hass.states.async_remove("vacuum.autre_marque")
    await hass.async_block_till_done()
    assert conversation.general
    unregister()


async def test_robot_that_is_not_exposed_has_no_sentence(hass, conversation):
    """Robot retiré des entités exposées à Assist (Paramètres → Assistants vocaux) : aucune phrase,
    tout de suite ; remises quand il est de nouveau exposé."""
    entry = loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
    async_expose_entity(hass, assist.ASSISTANT, "vacuum.robot", False)
    unregister = await _setup(hass)
    async for _ in _add_zone(hass, entry, "Canapé"):
        assert conversation.handlers == {}
        async_expose_entity(hass, assist.ASSISTANT, "vacuum.robot", True)
        await hass.async_block_till_done()
        assert conversation.general and conversation.rooms("Cuisine") and conversation.zones("Canapé")
        async_expose_entity(hass, assist.ASSISTANT, "vacuum.robot", False)
        await hass.async_block_till_done()
        assert conversation.handlers == {}
    unregister()


async def test_sentences_come_and_go_with_the_robot(hass, conversation):
    """Robot à sa base, HA redémarré ou intégration rechargée : le dernier état de l'aspirateur est
    écrit avant que l'appareil soit « chargé », et le suivant peut tarder des heures. Déchargé, ses
    phrases sont rendues à Home Assistant."""
    unregister = await _setup(hass)
    entry = loaded_robot(hass, robot_with_rooms({4: "Cuisine"}), loaded=False)
    async for _ in _add_zone(hass, entry, "Canapé"):
        assert conversation.handlers == {}
        for _again in range(2):
            entry.mock_state(hass, ConfigEntryState.LOADED)
            await hass.async_block_till_done()
            assert conversation.general and conversation.rooms("Cuisine") and conversation.zones("Canapé")
            entry.mock_state(hass, ConfigEntryState.NOT_LOADED)
            await hass.async_block_till_done()
            assert conversation.handlers == {}
    unregister()


async def test_room_sentences_follow_the_known_rooms(hass, conversation):
    robot = robot_with_rooms({})
    loaded_robot(hass, robot)
    unregister = await _setup(hass)
    assert conversation.general and len(conversation.handlers) == 3  # aucune pièce connue
    robot.status.map_data_list = robot_with_rooms({4: "Cuisine"}).status.map_data_list
    hass.states.async_set("vacuum.robot", "cleaning")
    await hass.async_block_till_done()
    assert conversation.rooms("Cuisine") and len(conversation.handlers) == 4
    # Changement d'état sans nouvelle pièce : rien de réinscrit.
    before = conversation.registrations
    hass.states.async_set("vacuum.robot", "docked")
    await hass.async_block_till_done()
    assert conversation.registrations == before
    robot.status.map_data_list = robot_with_rooms({4: "Bureau"}).status.map_data_list
    hass.states.async_set("vacuum.robot", "cleaning")
    await hass.async_block_till_done()
    assert conversation.rooms("Bureau") and not conversation.rooms("Cuisine")
    unregister()
    assert conversation.handlers == {}


async def test_room_sentence_cleans_the_rooms(hass, conversation):
    clean = async_mock_service(hass, DOMAIN, "vacuum_clean_segment")
    loaded_robot(hass, robot_with_rooms({4: "Cuisine", 5: "Séjour"}))
    unregister = await _setup(hass)
    spoken = Context(user_id="u1")
    assert await conversation.say("Nettoie la cuisine et le séjour deux fois", context=spoken) == "C'est parti : Cuisine, Séjour."
    assert [c.data for c in clean] == [{"entity_id": "vacuum.robot", "segments": [4, 5], "repeats": 2}]
    assert clean[0].context is spoken
    unregister()


async def test_zone_sentence_cleans_the_zone(hass, conversation):
    entry = loaded_robot(hass, robot_with_rooms({}))
    unregister = await _setup(hass)
    calls = []

    async def clean(_hass, entry_id, names, repeats=1, context=None):
        calls.append((entry_id, names, repeats, context))

    spoken = Context(user_id="u1")
    with patch.object(assist_zones, "async_clean_zones", clean):
        async for _ in _add_zone(hass, entry, "Canapé"):
            assert await conversation.say("nettoie la zone canapé deux fois", context=spoken) == "C'est parti : zone Canapé."
            [on_zone] = conversation.zones("Canapé")
            said = SimpleNamespace(text="clean the sofa zone", language="en", context=spoken)
            assert await on_zone(said, None) == "I can't find the zone “sofa”."
    assert calls == [(entry.entry_id, ["Canapé"], 2, spoken)]
    unregister()


@pytest.mark.parametrize("state", ["unavailable", None])
async def test_unreachable_robot_is_never_announced_as_started(hass, conversation, state):
    """HA ignore, sans erreur, une action sur un aspirateur indisponible : Assist répondait
    « Nettoyage lancé » alors que rien ne partait."""
    sent = [async_mock_service(hass, "vacuum", s) for s in ("start", "stop", "return_to_base")]
    sent.append(async_mock_service(hass, DOMAIN, "vacuum_clean_segment"))
    loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
    if state:
        hass.states.async_set("vacuum.robot", state)
    else:
        hass.states.async_remove("vacuum.robot")
    unregister = await _setup(hass)
    said = SimpleNamespace(text="nettoie la cuisine", language="fr", context=None)
    answers = {await handler(said, None) for handler in conversation.handlers.values()}
    unregister()
    assert answers == {"L'aspirateur est injoignable : la commande n'est pas partie."}
    assert sent == [[], [], [], []]


async def test_order_after_the_last_vacuum_is_gone(hass):
    """Robot déchargé entre la phrase et sa réponse : on le dit, rien n'est envoyé."""
    assert await async_setup_component(hass, "homeassistant", {})
    assert await assist.order_reply(hass, "start", "start", assist.ANSWERS["fr"]) == assist.ANSWERS["fr"]["none"]


async def test_sentences_are_compiled_outside_of_the_event_loop(hass, conversation):
    """Une vingtaine de noms de pièces : des dizaines de millisecondes d'analyse."""
    threads = []
    compiled = assist_setup.sentences_compile

    def spy(sentences):
        threads.append(threading.get_ident())
        return compiled(sentences)

    loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
    with patch.object(assist_setup, "sentences_compile", spy):
        unregister = await _setup(hass)
    assert conversation.rooms("Cuisine")
    assert len(threads) == 4 and threading.get_ident() not in threads
    unregister()


async def test_unreadable_names_are_not_registered(hass, conversation):
    with patch.object(assist_setup, "sentences_compile", return_value=False):
        loaded_robot(hass, robot_with_rooms({4: "Cuisine"}))
        unregister = await _setup(hass)
        assert conversation.handlers == {}
        unregister()


# --- Une seule mise à jour à la fois -------------------------------------------------------


def _phrases(hass, conversation, wanted):
    async def handler(_user_input, _result):
        return "ok"

    return assist_setup.Phrases(hass, conversation, handler, wanted)


async def test_requests_during_a_refresh_run_once_more(hass, conversation):
    """Demandes pendant un calcul : un seul autre ensuite, avec les dernières phrases."""
    names, calls, release = ["canapé"], 0, asyncio.Event()

    async def wanted():
        nonlocal calls
        calls += 1
        if calls == 1:
            await release.wait()
        return [f"nettoie {n}" for n in names]

    phrases = _phrases(hass, conversation, wanted)
    phrases.refresh()
    names.append("bureau")
    phrases.refresh()
    phrases.refresh()
    release.set()
    await hass.async_block_till_done()
    assert calls == 2
    assert list(conversation.handlers) == [("nettoie canapé", "nettoie bureau")]
    phrases.close()
    assert conversation.handlers == {}


async def test_nothing_is_registered_after_the_end(hass, conversation):
    """Dernier robot retiré pendant un calcul : rien d'inscrit une fois tout retiré."""
    release = asyncio.Event()

    async def wanted():
        await release.wait()
        return ["nettoie canapé"]

    phrases = _phrases(hass, conversation, wanted)
    phrases.refresh()
    phrases.close()
    release.set()
    await hass.async_block_till_done()
    assert conversation.handlers == {}


async def test_failed_refresh_is_logged_once_and_retried(hass, conversation, caplog):
    """Zones illisibles : une erreur dans le journal, pas une à chaque mise à jour du robot ; les
    phrases reviennent dès que la lecture réussit."""
    broken = True

    async def wanted():
        if broken:
            raise OSError("zones illisibles")
        return ["nettoie canapé"]

    phrases = _phrases(hass, conversation, wanted)
    for _ in range(3):
        phrases.refresh()
        await hass.async_block_till_done()
    assert conversation.handlers == {}
    assert sum("phrases Assist non mises à jour" in r.getMessage() for r in caplog.records) == 1
    broken = False
    phrases.refresh()
    await hass.async_block_till_done()
    assert list(conversation.handlers) == [("nettoie canapé",)]
    phrases.close()
