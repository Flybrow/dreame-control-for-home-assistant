"""Commandes vocales Assist : phrases inscrites auprès de l'assistant vocal de Home Assistant et tenues à
jour (pièces et ordres simples : assist.py ; zones nommées : assist_zones.py).

Chaque groupe de phrases est un déclencheur « phrase » (`conversation`), comme dans une automatisation."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from homeassistant.components.homeassistant.exposed_entities import async_listen_entity_updates
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED
from homeassistant.const import CONF_COMMAND, CONF_PLATFORM
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import TrackStates, async_track_state_change_filtered
from homeassistant.helpers.script import ScriptRunResult
from homeassistant.helpers.trigger import async_initialize_triggers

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
        # Le type seulement : le texte de l'erreur cite la phrase, donc le nom des pièces.
        LOGGER.warning("Assist sentences skipped (unreadable room or zone names): %s", type(err).__name__)
        return False
    return True


# Réponse à une phrase : son texte, sa langue (« fr » ou « en ») et la personne qui parle.
type Answer = Callable[[str, str, Context], Awaitable[str]]


class Phrases:
    """Phrases d'un même usage : réinscrites seulement quand elles changent, aucune si la liste est
    vide. `wanted` rend les phrases voulues. Un seul calcul à la fois ; une ou plusieurs demandes
    pendant un calcul en relancent un seul après."""

    def __init__(self, hass: HomeAssistant, answer: Answer, wanted: Callable[[], Awaitable[list[str]]]) -> None:
        self._hass = hass
        self._answer = answer
        self._wanted = wanted
        self._sentences: list[str] = []
        self._unregister: CALLBACK_TYPE | None = None
        self._task: asyncio.Task[None] | None = None
        self._asked = False
        self._failed = False
        self._closed = False

    @callback
    def refresh(self, *_args) -> None:
        self._asked = True
        if self._task is None or self._task.done():
            self._task = self._hass.async_create_task(self._async_refresh(), f"{DOMAIN} Assist sentences")

    @callback
    def close(self) -> None:
        # Le calcul en cours se termine sans rien inscrire. Annulé, il pourrait laisser des phrases inscrites sans
        # de quoi les retirer.
        self._closed = True
        self._withdraw()

    @callback
    def _withdraw(self) -> None:
        self._sentences = []
        if self._unregister:
            self._unregister()
            self._unregister = None

    async def _async_refresh(self) -> None:
        while self._asked and not self._closed:
            self._asked = False
            try:
                await self._async_update(await self._wanted())
                self._failed = False
            except Exception:  # noqa: BLE001 - les autres phrases restent
                # Une fois, pas à chaque demande.
                if not self._failed:
                    LOGGER.exception("Assist sentences not updated")
                self._failed = True

    async def _async_update(self, sentences: list[str]) -> None:
        if sentences == self._sentences:
            return
        # Compilation de quelques dizaines de noms : trop longue pour la boucle d'événements.
        valid = bool(sentences) and await self._hass.async_add_executor_job(sentences_compile, sentences)
        self._withdraw()
        if valid and not self._closed:
            trigger = {CONF_PLATFORM: "conversation", CONF_COMMAND: sentences}
            self._unregister = await async_initialize_triggers(
                self._hass, [trigger], self._async_said, DOMAIN, "Assist", self._log
            )
            if self._unregister is None:
                raise HomeAssistantError("Home Assistant did not register them")
            if self._closed:
                self._withdraw()
        self._sentences = sentences

    @callback
    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        """Ce que Home Assistant dit de l'inscription : une fois, comme ci-dessus."""
        if not self._failed:
            LOGGER.log(level, message, **kwargs)

    async def _async_said(self, variables: dict[str, Any], _context: Context | None = None) -> ScriptRunResult:
        """Phrase reconnue : ce que l'assistant répond, sous la forme que rend une automatisation."""
        said = variables["trigger"]["user_input"]
        lang = "fr" if str(said["language"] or "").startswith("fr") else "en"
        return ScriptRunResult(await self._answer(said["text"], lang, Context(**said["context"])), None, variables)


@callback
def async_setup_assist(hass: HomeAssistant) -> CALLBACK_TYPE | None:
    """Inscrit les phrases ; rend de quoi les retirer (None : Home Assistant sans assistant vocal)."""
    # Chargé avant nous quand il est présent (« after_dependencies »).
    if "conversation" not in hass.config.components:
        return None

    async def on_rooms(text: str, lang: str, context: Context) -> str:
        return await rooms_reply(hass, rooms_text(text), ANSWERS[lang], context)

    async def wanted_rooms() -> list[str]:
        return room_sentences(known_room_names(hass))

    async def on_zone(text: str, lang: str, context: Context) -> str:
        return await zones_reply(hass, text, ZONE_ANSWERS[lang], context)

    async def wanted_zones() -> list[str]:
        return zone_sentences(await known_zone_names(hass))

    def order(service: str, reply: str, sentences: list[str]) -> Phrases:
        async def on_order(_text: str, lang: str, context: Context) -> str:
            return await order_reply(hass, service, reply, ANSWERS[lang], context)

        async def wanted() -> list[str]:
            return sentences if only_vacuum(hass) else []

        return Phrases(hass, on_order, wanted)

    zones = Phrases(hass, on_zone, wanted_zones)
    others = (
        Phrases(hass, on_rooms, wanted_rooms),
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
