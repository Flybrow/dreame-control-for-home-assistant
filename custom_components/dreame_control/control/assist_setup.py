"""Commandes vocales Assist : phrases inscrites auprès du gestionnaire de conversation de Home
Assistant et tenues à jour (pièces et ordres simples : assist.py ; zones nommées : assist_zones.py)."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from homeassistant.components.homeassistant.exposed_entities import async_listen_entity_updates
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered

from ..const import DOMAIN, LOGGER
from .assist import (
    ANSWERS,
    ASSISTANT,
    DOCK,
    START,
    STOP,
    known_room_names,
    only_vacuum,
    order_reply,
    room_sentences,
    rooms_reply,
    rooms_text,
)
from .assist_zones import ZONE_ANSWERS, known_zone_names, zone_sentences, zones_reply
from .local_map import SIGNAL_ANY_UPDATED


def sentences_compile(sentences: list[str]) -> bool:
    """Vérifie que hassil compile les phrases (HA ne les compile qu'à la première phrase
    reçue : une erreur ferait alors échouer toutes les commandes vocales)."""
    from hassil import Intents  # installé avec l'assistant vocal de HA

    try:
        intents = Intents.from_dict({"language": "fr", "intents": {"dc": {"data": [{"sentences": sentences}]}}})
        # Analyse paresseuse dans hassil : la lire pour la forcer.
        for intent in intents.intents.values():
            for data in intent.data:
                _ = data.sentences
    except Exception as err:  # noqa: BLE001 - toute erreur de hassil
        LOGGER.warning("Assist : phrases ignorées (noms de pièces ou de zones illisibles) : %s", err)
        return False
    return True


class Phrases:
    """Phrases d'un même usage : réinscrites seulement quand elles changent, aucune si la liste est
    vide. `wanted` rend les phrases voulues. Un seul calcul à la fois ; une ou plusieurs demandes
    pendant un calcul en relancent un seul après."""

    def __init__(self, hass: HomeAssistant, manager, handler, wanted: Callable[[], Awaitable[list[str]]]) -> None:
        self._hass = hass
        self._manager = manager
        self._handler = handler
        self._wanted = wanted
        self._sentences: list[str] = []
        self._unregister: CALLBACK_TYPE | None = None
        self._task: asyncio.Task[None] | None = None
        self._asked = False
        self._failed = False

    @callback
    def refresh(self, *_args) -> None:
        self._asked = True
        if self._task is None or self._task.done():
            self._task = self._hass.async_create_task(self._async_refresh(), f"{DOMAIN} Assist sentences")

    @callback
    def close(self) -> None:
        if self._task:
            self._task.cancel()
        self._withdraw()

    @callback
    def _withdraw(self) -> None:
        if self._unregister:
            self._unregister()
            self._unregister = None

    async def _async_refresh(self) -> None:
        while self._asked:
            self._asked = False
            try:
                await self._async_update(await self._wanted())
                self._failed = False
            except Exception:  # noqa: BLE001 - les autres phrases restent
                # Une fois, pas à chaque demande.
                if not self._failed:
                    LOGGER.exception("Dreame Control : phrases Assist non mises à jour")
                self._failed = True

    async def _async_update(self, sentences: list[str]) -> None:
        if sentences == self._sentences:
            return
        # Compilation de quelques dizaines de noms : trop longue pour la boucle d'événements.
        valid = bool(sentences) and await self._hass.async_add_executor_job(sentences_compile, sentences)
        self._withdraw()
        self._sentences = sentences
        if valid:
            self._unregister = self._manager.register_trigger(sentences, self._handler)


def _lang(user_input) -> str:
    return "fr" if str(user_input.language or "").startswith("fr") else "en"


@callback
def async_setup_assist(hass: HomeAssistant) -> CALLBACK_TYPE | None:
    """Inscrit les phrases ; rend de quoi les retirer (None : Home Assistant sans assistant vocal)."""
    # Chargé avant nous quand il est présent (« after_dependencies »).
    if "conversation" not in hass.config.components:
        return None
    from homeassistant.components.conversation.agent_manager import get_agent_manager

    manager = get_agent_manager(hass)

    async def on_rooms(user_input, _result) -> str:
        return await rooms_reply(hass, rooms_text(user_input.text), ANSWERS[_lang(user_input)], user_input.context)

    async def wanted_rooms() -> list[str]:
        return room_sentences(known_room_names(hass))

    async def on_zone(user_input, _result) -> str:
        return await zones_reply(hass, user_input.text, ZONE_ANSWERS[_lang(user_input)], user_input.context)

    async def wanted_zones() -> list[str]:
        return zone_sentences(await known_zone_names(hass))

    def order(service: str, reply: str, sentences: list[str]) -> Phrases:
        async def on_order(user_input, _result) -> str:
            return await order_reply(hass, service, reply, ANSWERS[_lang(user_input)], user_input.context)

        async def wanted() -> list[str]:
            return sentences if only_vacuum(hass) else []

        return Phrases(hass, manager, on_order, wanted)

    zones = Phrases(hass, manager, on_zone, wanted_zones)
    others = (
        Phrases(hass, manager, on_rooms, wanted_rooms),
        order("start", "start", START),
        order("stop", "stop", STOP),
        order("return_to_base", "dock", DOCK),
    )

    @callback
    def refresh_others(_event=None) -> None:
        for phrases in others:
            phrases.refresh()

    @callback
    def refresh_all() -> None:
        zones.refresh()
        refresh_others()

    @callback
    def entry_changed(_change, entry) -> None:
        # Appareil chargé ou déchargé : ses pièces et ses zones ne sont lisibles qu'une fois
        # l'entrée « chargée », après le dernier état de son aspirateur (robot à sa base : le
        # suivant peut tarder des heures).
        if entry.domain == DOMAIN:
            refresh_all()

    unsubs = (
        # Pièces renommées, étage changé, aspirateur ajouté ou retiré (d'une autre marque compris).
        async_track_state_change_filtered(hass, TrackStates(False, set(), {"vacuum"}), refresh_others).async_remove,
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, entry_changed),
        async_dispatcher_connect(hass, SIGNAL_ANY_UPDATED, zones.refresh),
        async_listen_entity_updates(hass, ASSISTANT, refresh_all),
    )
    refresh_all()

    @callback
    def unregister() -> None:
        for unsub in unsubs:
            unsub()
        for phrases in (zones, *others):
            phrases.close()

    return unregister
