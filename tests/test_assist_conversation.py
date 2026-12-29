"""Commandes vocales avec le vrai assistant de Home Assistant : de la phrase dite à l'ordre reçu par le robot."""

import os

import pytest

if not os.environ.get("CI"):  # le CI, lui, doit exécuter ces tests
    for library in ("hassil", "home_assistant_intents"):
        pytest.importorskip(library)

from homeassistant.components import conversation
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import Context
from homeassistant.setup import async_setup_component

from custom_components.dreame_control.const import DOMAIN

from .ha_tools import async_capture_events
from .simulated_robot import last_redraw, simulated, started


async def _say(hass, text, language="fr", user=None):
    spoken = await conversation.async_converse(hass, text, None, Context(user_id=user and user.id), language=language)
    return spoken.response.speech["plain"]["speech"]


@pytest.mark.parametrize(
    ("text", "language", "reply", "domain", "service", "data"),
    [
        ("Nettoie la pièce 1 et la pièce 2", "fr", "C'est parti : Pièce 1, Pièce 2.", DOMAIN, "vacuum_clean_segment", [1, 2]),
        ("lance l'aspirateur", "fr", "Nettoyage lancé.", "vacuum", "start", None),
        ("stop the robot", "en", "Vacuum stopped.", "vacuum", "stop", None),
    ],
)
async def test_sentence_becomes_an_order(hass, hass_admin_user, text, language, reply, domain, service, data):
    """La phrase est reconnue par Home Assistant, l'ordre part au nom de la personne qui parle, et l'assistant dit
    notre réponse. L'aspirateur retiré, la phrase n'est plus à nous."""
    with simulated(hass) as robots:
        assert await async_setup_component(hass, "homeassistant", {})
        assert await async_setup_component(hass, "conversation", {})
        entry = await started(hass)
        calls = async_capture_events(hass, EVENT_CALL_SERVICE)
        assert await _say(hass, text, language, hass_admin_user) == reply
        await hass.async_block_till_done()
        [call] = [c for c in calls if (c.data["domain"], c.data["service"]) == (domain, service)]
        assert call.context.user_id == hass_admin_user.id
        assert call.data["service_data"].get("segments") == data
        assert robots[0]._protocol.orders
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert await _say(hass, text, language, hass_admin_user) != reply
        await last_redraw(hass)
