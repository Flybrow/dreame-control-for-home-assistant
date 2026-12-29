"""Notifications téléphone et liste « À faire ».

- Nettoyage terminé : surface, durée et image de la carte.
- Erreur : explication et boutons d'action (Reprendre, Base) sur l'appli mobile.
- Consommable usé : notification et ajout à la liste « À faire » (une seule fois
  par usure ; réarmé quand la pièce est remise à zéro).
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.helpers.entity_registry import EVENT_ENTITY_REGISTRY_UPDATED

from ..const import DOMAIN, LOGGER
from .devices import entities_of
from .settings import Settings
from .task_passes import in_task
from .task_summary import area_time, is_false_start

ACTION_PREFIX = "DREAME_CONTROL"
EVENT_ACTION = "mobile_app_notification_action"
# Envoyé par le backend quand une tâche se termine vraiment (pas un retour recharge).
EVENT_TASK = f"{DOMAIN}_task_status"
# Tâche finie, mais retour à la base, vidage ou lavage en pause : « Démarrer » le continue.
PAUSED_AFTER_TASK = ("returning_paused", "returning_to_empty_paused", "returning_to_wash_paused", "washing_paused")
# Même fin de tâche reçue plusieurs fois (le robot la renvoie dans la même seconde) : une
# seule notification. Un nouveau départ entre-temps réarme toujours la notification.
FINISHED_REPEAT_WINDOW = 60

TEXTS = {
    "en": {
        "finished": "Cleaning finished",
        "error": "Robot vacuum: problem",
        "consumable": "{name}: {value} % left",
        "consumable_body": "Time to replace it.",
        "todo": "Replace: {name}",
        "dirty_body": "It needs cleaning.",
        "dirty_todo": "Clean: {name}",
        "resume": "Resume",
        "dock": "Dock",
    },
    "fr": {
        "finished": "Nettoyage terminé",
        "error": "Aspirateur : problème",
        "consumable": "{name} : {value} % restants",
        "consumable_body": "Il est temps de le remplacer.",
        "todo": "Remplacer : {name}",
        "dirty_body": "Un nettoyage est nécessaire.",
        "dirty_todo": "Nettoyer : {name}",
        "resume": "Reprendre",
        "dock": "Base",
    },
}


def _to_clean(key: str) -> bool:
    """Pièce à nettoyer, pas à remplacer (capteurs, roue, réservoir d'eau sale, planche à
    laver…) : la clé du capteur d'usure le dit."""
    return "dirty" in key or "cleaning" in key


def _resumable(state: State) -> bool:
    """« Démarrer » reprend quelque chose ; sinon il lancerait un nettoyage complet."""
    attributes = state.attributes
    return in_task(state.state, attributes) or any(attributes.get(paused) for paused in PAUSED_AFTER_TASK)


# Délai avant un nouvel essai d'alerte qu'aucune cible n'a reçue (secondes).
RETRY_S = 3600


def _monotonic() -> float:
    """Horloge des nouveaux essais (remplaçable dans les tests sans toucher à celle de HA)."""
    return time.monotonic()


class Notifier:
    def __init__(self, hass: HomeAssistant, entry_id: str, settings: Settings) -> None:
        self._hass = hass
        self._entry_id = entry_id
        self._settings = settings
        # Consommables dont l'alerte est en cours d'envoi.
        self._sending: set[str] = set()
        # Alerte jamais remise (cibles introuvables) : prochain essai pas avant (time.monotonic).
        self._retry_at: dict[str, float] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._mac = ""
        self._ents: dict[str, dict[str, str]] | None = None
        self._last_error: str | None = None
        # Faux tant que l'état d'erreur n'a pas encore été lu une première fois.
        self._error_known = False
        # Dernière fin de tâche notifiée : (surface, durée) et instant.
        self._last_finished: tuple[tuple[str, str], float] | None = None

    def _language(self) -> str:
        """Langue des notifications du téléphone : celle de HA si elle est traduite, sinon l'anglais."""
        language = (self._hass.config.language or "en").split("-")[0]
        return language if language in TEXTS else "en"

    def _texts(self) -> dict[str, str]:
        return TEXTS[self._language()]

    def _entities(self) -> dict[str, dict[str, str]]:
        # Calculé une fois, puis à chaque changement du registre (renommage, bascule…).
        if self._ents is None:
            self._ents = entities_of(self._hass, self._entry_id, self._mac)
        return self._ents

    def _vacuum(self) -> str | None:
        return next(iter(self._entities().get("vacuum", {}).values()), None)

    @callback
    def start(self, coordinator) -> None:
        self._mac = coordinator.device.mac if coordinator.device else ""
        self._unsubs.append(coordinator.async_add_listener(self._on_update))
        self._unsubs.append(self._hass.bus.async_listen(EVENT_ACTION, self._on_action))
        self._unsubs.append(self._hass.bus.async_listen(EVENT_TASK, self._on_task))
        self._unsubs.append(self._hass.bus.async_listen(EVENT_ENTITY_REGISTRY_UPDATED, self._on_registry))

    @callback
    def _on_registry(self, _event: Event) -> None:
        self._ents = None

    @callback
    def stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()

    # --- Détection ----------------------------------------------------------

    @callback
    def _on_task(self, event: Event) -> None:
        """Fin de nettoyage (tâche terminée, pas un retour à la base pour recharger)."""
        if event.data.get("entity_id") != self._vacuum():
            return
        if not event.data.get("completed"):
            # Nouveau départ : la prochaine fin sera notifiée, même avec les mêmes valeurs.
            self._last_finished = None
            return
        if not self._settings.data["notify_finished"]:
            return
        ents = self._entities()
        area = event.data.get("cleaned_area")
        minutes = event.data.get("cleaning_time")
        if area is None:
            area = self._value(ents, "cleaned_area")
        if minutes is None:
            minutes = self._value(ents, "cleaning_time")
        if is_false_start(area, minutes):
            self._last_finished = None
            return
        key = (str(area), str(minutes))
        now = time.monotonic()
        if self._last_finished and self._last_finished[0] == key and now - self._last_finished[1] < FINISHED_REPEAT_WINDOW:
            return
        self._last_finished = (key, now)
        camera = ents.get("camera", {}).get("map_map")
        self._notify(
            self._texts()["finished"],
            f"{area_time(self._language(), area, minutes)}.",
            {"image": f"/api/camera_proxy/{camera}"} if camera else {},
            "finished",
        )

    @callback
    def _on_update(self) -> None:
        ents = self._entities()
        self._check_error(ents)
        self._check_consumables(ents)

    @callback
    def _check_error(self, ents: dict[str, dict[str, str]]) -> None:
        """Nouvelle erreur signalée par le capteur « error ».

        Une erreur déjà là au démarrage n'est pas notifiée ; une indisponibilité
        passagère n'efface pas l'erreur connue (pas de seconde notification au retour).
        """
        error_id = ents.get("sensor", {}).get("error")
        error = self._hass.states.get(error_id) if error_id else None
        if error is None or error.state in ("unavailable", "unknown"):
            return
        error_key = None if error.state == "no_error" else error.state
        first = not self._error_known
        self._error_known = True
        if error_key and error_key != self._last_error and not first and self._settings.data["notify_error"]:
            t = self._texts()
            self._notify(
                t["error"],
                error.attributes.get("description") or error_key,
                {
                    "actions": [
                        {"action": f"{ACTION_PREFIX}_RESUME_{self._entry_id}", "title": t["resume"]},
                        {"action": f"{ACTION_PREFIX}_DOCK_{self._entry_id}", "title": t["dock"]},
                    ]
                },
                "error",
            )
        self._last_error = error_key

    def _value(self, ents: dict[str, dict[str, str]], key: str) -> str | None:
        entity_id = ents.get("sensor", {}).get(key)
        state = self._hass.states.get(entity_id) if entity_id else None
        return state.state if state and state.state not in ("unknown", "unavailable") else None

    @callback
    def _check_consumables(self, ents: dict[str, dict[str, str]]) -> None:
        data = self._settings.data
        threshold = data["consumable_threshold"]
        changed = False
        for key, entity_id in ents.get("sensor", {}).items():
            if not key.endswith("_left") or key.endswith("_time_left"):
                continue
            state = self._hass.states.get(entity_id)
            # Usure en % seulement (pas les minutes de séchage « drying_left »).
            if state is None or state.attributes.get("unit_of_measurement") != "%":
                continue
            try:
                value = float(state.state) if state else None
            except ValueError:
                value = None
            if value is None:
                continue
            if value > threshold:
                if key in self._settings.notified:
                    self._settings.notified.discard(key)
                    changed = True
                continue
            # Déjà prévenu, ou envoi en cours (un second passage ne le double pas).
            if key in self._settings.notified or key in self._sending:
                continue
            # Dernier essai sans aucune remise : pas un nouvel essai (et un avertissement dans le
            # journal) à chaque mise à jour du robot, au plus un par heure.
            if _monotonic() < self._retry_at.get(key, 0):
                continue
            name = state.attributes.get("friendly_name", key)
            t = self._texts()
            body, todo = (t["dirty_body"], t["dirty_todo"]) if _to_clean(key) else (t["consumable_body"], t["todo"])
            calls: list[tuple[str, str, dict[str, Any]]] = []
            if data["notify_consumable"]:
                calls += self._notify_calls(t["consumable"].format(name=name, value=int(value)), body, {}, f"consumable_{key}")
            if data["todo_entity"]:
                calls.append(("todo", "add_item", {"entity_id": data["todo_entity"], "item": todo.format(name=name)}))
            if not calls:
                # Alertes coupées : noté, pour ne pas prévenir plus tard d'une usure ancienne.
                # Actives, mais personne à prévenir encore : le téléphone choisi ensuite le sera.
                if not data["notify_consumable"]:
                    self._settings.notified.add(key)
                    changed = True
                continue
            self._sending.add(key)
            self._hass.async_create_task(self._deliver_consumable(key, calls))
        if changed:
            self._hass.async_create_task(self._settings.async_save_quietly())

    # --- Envoi et actions ---------------------------------------------------

    async def _deliver_consumable(self, key: str, calls: list[tuple[str, str, dict[str, Any]]]) -> None:
        """Consommable « prévenu » seulement si au moins un envoi a réussi : une cible
        introuvable (appli réinstallée, liste supprimée) n'éteint pas l'alerte pour de bon."""
        try:
            results = await asyncio.gather(*(self._safe_call(*call) for call in calls))
        finally:
            self._sending.discard(key)
        if any(results):
            self._retry_at.pop(key, None)
            self._settings.notified.add(key)
            await self._settings.async_save_quietly()
        else:
            self._retry_at[key] = _monotonic() + RETRY_S

    def _notify_calls(self, title: str, message: str, extra: dict[str, Any], kind: str) -> list[tuple[str, str, dict[str, Any]]]:
        """Une étiquette par type (et par consommable) : sur le téléphone, une fin de
        nettoyage ne remplace plus une erreur encore non lue."""
        return [
            ("notify", target, {"title": title, "message": message, "data": {"tag": f"{DOMAIN}_{self._entry_id}_{kind}", **extra}})
            for target in self._settings.data["notify_targets"]
        ]

    @callback
    def _notify(self, title: str, message: str, extra: dict[str, Any], kind: str) -> None:
        for call in self._notify_calls(title, message, extra, kind):
            self._hass.async_create_task(self._safe_call(*call))

    async def _safe_call(self, domain: str, service: str, data: dict[str, Any]) -> bool:
        """Envoi qui ne casse rien s'il échoue (journalisé) ; vrai s'il a réussi."""
        try:
            await self._hass.services.async_call(domain, service, data, blocking=True)
        except Exception as err:  # noqa: BLE001 - une notification ratée ne doit rien casser
            LOGGER.warning("Dreame Control : %s.%s a échoué : %s", domain, service, err)
            return False
        return True

    @callback
    def _on_action(self, event: Event) -> None:
        action = str(event.data.get("action", ""))
        if not action.startswith(f"{ACTION_PREFIX}_") or not action.endswith(self._entry_id):
            return
        vacuum = self._vacuum()
        if not vacuum:
            return
        service = "start" if "_RESUME_" in action else "return_to_base" if "_DOCK_" in action else None
        state = self._hass.states.get(vacuum)
        if service == "start" and not (state and _resumable(state)):
            # Notification d'une erreur réglée depuis, nettoyage fini : « Démarrer » n'aurait rien
            # à reprendre et lancerait un nettoyage complet.
            LOGGER.info("Dreame Control : « Reprendre » ignoré, aucun nettoyage n'est en cours")
            return
        if service:
            self._hass.async_create_task(self._safe_call("vacuum", service, {"entity_id": vacuum}))
