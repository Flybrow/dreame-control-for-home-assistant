"""Outils communs aux commandes qui modifient le robot (cartes, pièces, zones).

- Robot hors ligne : refus immédiat, avec un message clair.
- Réponse du robot attendue et vérifiée : une commande refusée n'est jamais annoncée réussie.
- Un seul changement de carte à la fois par robot (double envoi, deux onglets).
- Sauvegarde et restauration de la carte par le robot, attendues jusqu'à leur vrai résultat.
"""

from __future__ import annotations

import asyncio
import functools
import time
import weakref
from collections import deque
from collections.abc import AsyncIterator, Callable
from concurrent.futures import Future
from contextlib import asynccontextmanager
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant

from ..const import DOMAIN, LOGGER
from ..dreame.types import DreameVacuumMapRecoveryStatus, DreameVacuumProperty, RecoveryMapType

# Nom envoyé au robot (carte, pièce) : espaces de bord retirés, jamais vide (l'amont effacerait
# le nom personnalisé au lieu de le changer), longueur bornée.
NAME = vol.All(str, vol.Strip, vol.Length(min=1, max=255))

# Attente de la fin de la sauvegarde ou de la restauration de carte par le robot, et relecture
# de son état (s).
BACKUP_TIMEOUT = 90
RESTORE_TIMEOUT = 60
READ_INTERVAL = 3


def error_text(err: BaseException) -> str:
    """Message d'une exception ; son type si elle n'en a pas."""
    return str(err) or type(err).__name__


# Refus d'une modification pendant un nettoyage (code « running »).
RUNNING_TEXT = "Not available while the robot is cleaning"


class RobotError(Exception):
    """Commande refusée ou robot injoignable : message transmis à l'interface."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def ensure_connected(device) -> None:
    if not device.device_connected:
        raise RobotError("offline", "The robot is offline")


def ensure_current(device) -> None:
    """Appareil déchargé (intégration rechargée) pendant une attente : l'ancien objet pourrait
    encore envoyer la modification par le cloud, en même temps qu'une autre faite sur le nouveau
    (le verrou est oublié au déchargement). Rien n'est envoyé ; elle peut être refaite."""
    if getattr(device, "disconnected", False):
        raise RobotError("reloaded", "The integration was reloaded during the change: nothing was sent")


def check_response(response: Any, what: str) -> None:
    """Réponse d'une commande synchrone : absente ou code ≠ 0 = refusée par le robot."""
    if response is None:
        raise RobotError("refused", f"The robot did not accept the command ({what})")
    for item in response if isinstance(response, list) else [response]:
        if isinstance(item, dict) and item.get("code", 0) != 0:
            raise RobotError("refused", f"The robot refused the command ({what}): code {item.get('code')}")


# Attente de la réponse du robot (s). Le pilote renonce après trois essais de 6 s ; les tapis partent en
# deux envois.
ANSWER_TIMEOUT = 60
# Dans l'interface : passé ce délai, elle dit la modification envoyée, pas encore confirmée.
CONFIRM_TIMEOUT = 15


async def answered(hass: HomeAssistant, fn, *args, wait: float = ANSWER_TIMEOUT, **kwargs) -> bool:
    """Commande du pilote, jusqu'à la réponse du robot : True s'il l'a acceptée, False s'il n'a encore rien
    répondu au bout de `wait` secondes. Refusée, ou sans réponse après tous les essais : l'erreur du pilote.

    Une commande que le pilote envoie sans attendre (changement de carte) rend la réponse à venir."""
    answer = await hass.async_add_executor_job(functools.partial(fn, *args, **kwargs))
    if not isinstance(answer, Future):
        return True
    try:
        await asyncio.wait_for(asyncio.wrap_future(answer), wait)
    except TimeoutError:
        return False
    return True


def edit_lock(hass: HomeAssistant, entry_id: str) -> asyncio.Lock:
    """Verrou par robot pour les modifications de carte."""
    locks: dict[str, asyncio.Lock] = hass.data.setdefault(f"{DOMAIN}_edit_locks", {})
    return locks.setdefault(entry_id, asyncio.Lock())


def forget_edit_lock(hass: HomeAssistant, entry_id: str) -> None:
    """Appareil déchargé (rechargement) : verrou oublié. Une tâche de l'ancien appareil qui le
    tiendrait encore (sauvegarde en attente) ne bloque plus le nouvel appareil (« busy »)."""
    hass.data.get(f"{DOMAIN}_edit_locks", {}).pop(entry_id, None)


@asynccontextmanager
async def map_change(hass: HomeAssistant, entry_id: str, device) -> AsyncIterator[None]:
    """Modification de carte : robot joignable, une seule à la fois (sinon refus « busy »)."""
    ensure_connected(device)
    lock = edit_lock(hass, entry_id)
    if lock.locked():
        raise RobotError("busy", "Another map change is in progress")
    async with lock:
        yield


def recovery_names(device, map_id) -> set[str] | None:
    """Fichiers des versions de récupération d'une carte enregistrée ; None si la liste
    n'est pas encore chargée."""
    map_data = (device.status.map_data_list or {}).get(map_id)
    if map_data is None or map_data.recovery_map_list is None:
        return None
    return {info.object_name for info in map_data.recovery_map_list if info.object_name}


# Après une preuve par l'état : attente (relectures) que la liste de récupération soit
# relue, pour que la sauvegarde y figure avant toute suite (restauration, sauvegarde
# suivante dont la liste « avant » doit déjà la contenir).
RECOVERY_REFRESH_TIMEOUT = 20

# Écart toléré entre l'horloge du robot (date des versions) et celle de Home Assistant (s).
CLOCK_MARGIN = 120
# Durée pendant laquelle la version d'une sauvegarde prouvée par l'état peut encore apparaître
# et compter pour une suivante (décalage d'horloge des deux côtés, durée de la sauvegarde).
PENDING_WINDOW = 2 * CLOCK_MARGIN + BACKUP_TIMEOUT


def _backup_versions(device, map_id, before: set[str], sent_at: float) -> dict[str, float]:
    """Versions de type SAUVEGARDE absentes de `before` et datées d'après `sent_at` (marge
    d'horloge comprise), avec leur date. Les versions « modifiée » que le robot crée lui-même
    après une fusion ou une division ne comptent pas : seule une vraie sauvegarde prouve une
    sauvegarde."""
    map_data = (device.status.map_data_list or {}).get(map_id)
    found: dict[str, float] = {}
    for info in (map_data.recovery_map_list or []) if map_data else []:
        if not info.object_name or info.object_name in before:
            continue
        if getattr(info, "map_type", None) != RecoveryMapType.BACKUP:
            continue
        date = getattr(info, "date", None)
        if date is not None and date.timestamp() >= sent_at - CLOCK_MARGIN:
            found[info.object_name] = date.timestamp()
    return found


def new_backup_version(device, map_id, before: set[str], sent_at: float, pending: list[tuple[set[str], float]] = ()) -> bool:
    """Une version de type SAUVEGARDE, absente avant l'envoi et datée d'après l'envoi, en plus
    de celles que des sauvegardes précédentes encore en attente (`pending`, voir `_pending`)
    doivent faire apparaître. La date d'une version (fin de la sauvegarde, horloge du robot)
    ne dit pas de laquelle elle vient : on compte toutes les versions apparues depuis la plus
    ancienne sauvegarde en attente (même trop anciennes pour prouver celle-ci), et il en faut
    une de plus que de sauvegardes attendues."""
    found = _backup_versions(device, map_id, before, sent_at)
    if not found or not pending:
        return bool(found)
    known, sent = pending[0]
    seen = _backup_versions(device, map_id, known, sent)
    return len(seen.keys() | found.keys()) > len(pending)


# Sauvegardes prouvées par l'état sans que leur version soit déjà dans la liste : par robot et
# par carte, [(versions connues alors, heure d'envoi)]. Leur version peut apparaître plus tard,
# pendant une sauvegarde suivante : elle ne doit pas servir de preuve à celle-ci.
_UNSEEN: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _pending(device, map_id) -> list[tuple[set[str], float]]:
    """Sauvegardes précédentes dont la version peut encore apparaître. Au-delà de deux marges
    d'horloge et de la durée d'une sauvegarde, leur version serait trop ancienne pour compter ;
    toutes apparues depuis la plus ancienne : plus rien d'attendu. Gardées si la sauvegarde en
    cours échoue."""
    items = [(known, sent) for known, sent in _UNSEEN.get(device, {}).get(map_id, []) if time.time() - sent <= PENDING_WINDOW]
    if items and len(_backup_versions(device, map_id, items[0][0], items[0][1])) >= len(items):
        items = []
    _UNSEEN.setdefault(device, {})[map_id] = items
    return list(items)


# Résultats d'une sauvegarde et d'une restauration : mêmes valeurs (la restauration a deux échecs).
_SUCCESS = DreameVacuumMapRecoveryStatus.SUCCESS.value
_FAILED = (DreameVacuumMapRecoveryStatus.FAIL.value, DreameVacuumMapRecoveryStatus.FAIL_2.value)


class _Outcome:
    """Résultat d'une sauvegarde ou d'une restauration, d'après ce que le robot répond. À créer
    avant l'envoi : le pilote garde ses réponses à partir de là (`_answers`, ajouté par la synchro),
    sans l'« en cours » qu'il note lui-même, et même si le robot efface son résultat aussitôt lu.

    Un résultat compte quand il vient de changer : celui qui était déjà là avant l'envoi, ou lu
    alors que l'état d'avant n'est pas connu, peut dater de l'opération précédente."""

    def __init__(self, device, prop: DreameVacuumProperty, before: int | None) -> None:
        # Bornée : rien ne s'accumule une fois l'attente finie.
        self._answers = device._answers[prop.value] = deque(maxlen=20)
        self._last = before

    def read(self) -> bool | None:
        """True : réussi ; False : échec ; None : rien de prouvé."""
        while self._answers:
            previous, self._last = self._last, self._answers.popleft()
            if self._last in (_SUCCESS, *_FAILED) and previous not in (None, self._last):
                return self._last == _SUCCESS
        return None


async def backup_map(hass: HomeAssistant, device, map_id) -> str:
    """Sauvegarde de la carte par le robot ; réussie seulement sur une preuve réelle.

    Preuves :
    - « version » : une version de type SAUVEGARDE apparaît, datée d'après l'envoi ;
    - « status » : le robot répond « réussi », alors que ce n'était pas déjà son état.
    Échec : il répond « échec », alors que ce n'était pas déjà son état ; ou aucune preuve en
    BACKUP_TIMEOUT secondes (l'interface propose alors de continuer sans sauvegarde).
    `map_id` : identifiant de la carte enregistrée (clé de map_data_list).
    Renvoie la preuve obtenue : "version" ou "status".
    """
    if map_id is None and device.status.selected_map:
        map_id = device.status.selected_map.map_id
    before = recovery_names(device, map_id) or set()
    pending = _pending(device, map_id)
    outcome = _Outcome(device, DreameVacuumProperty.MAP_BACKUP_STATUS, device.status.map_backup_status)
    sent_at = time.time()
    deadline = time.monotonic() + BACKUP_TIMEOUT
    try:
        await hass.async_add_executor_job(device.backup_map, map_id)
    except Exception as err:  # noqa: BLE001 - motif transmis à l'interface
        raise RobotError("backup_failed", error_text(err)) from err
    polls = 0
    while True:
        ensure_current(device)
        if new_backup_version(device, map_id, before, sent_at, pending):
            # Celle-ci et celles attendues sont apparues : plus rien d'attendu.
            _UNSEEN.get(device, {}).pop(map_id, None)
            return "version"
        done = outcome.read()
        if done:
            await _wait_list_refresh(device, map_id, recovery_names(device, map_id))
            ensure_current(device)
            if new_backup_version(device, map_id, before, sent_at, pending):
                _UNSEEN.get(device, {}).pop(map_id, None)
            else:
                _UNSEEN.setdefault(device, {})[map_id] = [*pending, (before | (recovery_names(device, map_id) or set()), sent_at)]
            return "status"
        if done is False:
            raise RobotError("backup_failed", "The robot could not back up its map")
        if polls >= BACKUP_TIMEOUT or time.monotonic() >= deadline:
            # Peut-être faite quand même (l'utilisateur peut choisir de continuer) : sa version,
            # listée en retard, ne doit pas servir de preuve à la suivante.
            _UNSEEN.setdefault(device, {})[map_id] = [*pending, (before | (recovery_names(device, map_id) or set()), sent_at)]
            raise RobotError("backup_failed", "The robot did not confirm the map backup in time")
        polls += 1
        await _read_again(hass, device, DreameVacuumProperty.MAP_BACKUP_STATUS, polls)


async def restore_map(hass: HomeAssistant, device, send: Callable[[], Any]) -> bool:
    """Restauration d'une version par le robot (`send` : envoi au robot, fait dans un fil).

    True : carte restaurée ; False : résultat pas encore connu (la carte l'affichera). Refus
    « refused » si le robot n'accepte pas la demande, « restore_failed » s'il n'a pas pu la faire."""
    outcome = _Outcome(device, DreameVacuumProperty.MAP_RECOVERY_STATUS, device.status.map_recovery_status)
    check_response(await hass.async_add_executor_job(send), "restore map")
    deadline = time.monotonic() + RESTORE_TIMEOUT
    polls = 0
    while (done := outcome.read()) is None and polls < RESTORE_TIMEOUT and time.monotonic() < deadline:
        if getattr(device, "disconnected", False):
            return False  # Intégration rechargée : le nouvel appareil relit tout
        polls += 1
        await _read_again(hass, device, DreameVacuumProperty.MAP_RECOVERY_STATUS, polls)
    if done:
        return True
    # Le pilote affiche déjà la version demandée : la vraie carte est relue.
    device._map_manager.request_next_map_list()
    device._map_manager.request_next_map(True)
    if done is False:
        raise RobotError("restore_failed", "The robot could not restore this version")
    return False


async def _read_again(hass: HomeAssistant, device, prop: DreameVacuumProperty, polls: int) -> None:
    """Attend une seconde ; relit d'abord l'état du robot, tout de suite puis une fois sur
    READ_INTERVAL. Au repos et sans message de sa part, le pilote peut ne le relire qu'une fois par
    minute : un « en cours » de quelques secondes passerait inaperçu."""
    if polls % READ_INTERVAL == 1:
        try:
            await hass.async_add_executor_job(device._request_properties, [prop])
        except Exception as err:  # noqa: BLE001 - nouvel essai quelques secondes plus tard
            LOGGER.debug("%s not read: %s", prop.name, err)
    await asyncio.sleep(1)


async def _wait_list_refresh(device, map_id, current: set[str] | None) -> None:
    """Attend (borné) que la liste de récupération change ; sans effet si elle ne change pas."""
    for _ in range(RECOVERY_REFRESH_TIMEOUT):
        if recovery_names(device, map_id) != current:
            return
        await asyncio.sleep(1)
