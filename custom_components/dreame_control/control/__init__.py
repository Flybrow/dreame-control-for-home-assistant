"""Couche Dreame Control : panneau, carte Lovelace et API WebSocket.

Ce paquet est propre au projet : la synchronisation avec le backend amont
(scripts/sync_upstream.py) ne le touche jamais.
"""

from __future__ import annotations

from homeassistant.components import persistent_notification
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntry, ConfigEntryChange
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import instance_id
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from ..const import DOMAIN, LOGGER
from . import local_map as local_map_api
from . import settings as settings_api
from .assist_setup import async_setup_assist
from .cleaning_zones import register_service as register_zone_service
from .const import DATA_CONTROL, DATA_STREAMS
from .devices import DATA_ROBOT_SALT
from .history import async_remove_history
from .local_map import async_remove_local_map
from .log_redact import async_redact_signed_urls
from .migration import async_remove_migration
from .notifier import Notifier
from .panel import DATA_PANEL_SHOWN, async_hide_panel, async_setup_panel, async_show_panel
from .robot_ops import forget_edit_lock
from .settings import async_load_settings, async_remove_settings
from .task_passes import DATA_TASKS, TaskPasses
from .websocket_api import async_setup_websocket

DATA_NOTIFIERS = f"{DOMAIN}_notifiers"
# Retrait des phrases Assist (suivies tant qu'il reste au moins un appareil).
DATA_ASSIST = f"{DOMAIN}_assist"


def _has_robot(hass: HomeAssistant) -> bool:
    """Au moins un appareil configuré et actif, même s'il n'a pas pu être chargé."""
    return bool(hass.config_entries.async_entries(DOMAIN, include_ignore=False, include_disabled=False))


async def async_setup_control(hass: HomeAssistant) -> None:
    """Sert l'interface et inscrit les commandes WebSocket (une seule fois).

    Panneau latéral et script de l'interface : présents dès qu'un appareil est CONFIGURÉ, même
    s'il n'a pas pu être chargé (robot injoignable au démarrage) ; ajoutés dès la création d'une
    entrée, retirés avec la dernière (supprimée ou désactivée). Un simple rechargement ne les
    retire pas (pas de clignotement du panneau).
    Phrases Assist : seulement avec un appareil chargé (voir ci-dessous).
    """
    if hass.data.get(DATA_CONTROL):
        return
    hass.data[DATA_CONTROL] = True
    # Adresses de fichiers signées (plan du logement) jamais écrites en entier dans le journal.
    async_redact_signed_urls()
    # Sel de l'identifiant stable des robots (fichiers de sauvegarde).
    hass.data[DATA_ROBOT_SALT] = await instance_id.async_get(hass)
    async_setup_websocket(hass)
    settings_api.register(hass)
    local_map_api.register(hass)
    register_zone_service(hass)
    await async_setup_panel(hass)
    if _has_robot(hass):
        await async_show_panel(hass)

    @callback
    def _entry_changed(_change: ConfigEntryChange, entry: ConfigEntry) -> None:
        # Envoyé avant le chargement d'une nouvelle entrée (le panneau ne dépend pas de sa
        # réussite), puis à chaque changement d'état et après son retrait de la liste.
        if entry.domain != DOMAIN:
            return
        if not _has_robot(hass):
            async_hide_panel(hass)
            if unregister := hass.data.pop(DATA_ASSIST, None):
                unregister()
        elif DATA_PANEL_SHOWN not in hass.data:
            hass.async_create_task(async_show_panel(hass))

    async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, _entry_changed)


async def async_setup_entry_control(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Par appareil : réglages Dreame Control et notifications.

    Appelée une fois le robot connecté et ses entités chargées : une erreur ici (réglages
    illisibles…) ne doit pas faire échouer l'entrée, qui resterait connectée sans être
    déchargée (une nouvelle tentative ouvrirait une seconde connexion). Le robot reste donc
    utilisable ; seules les fonctions Dreame Control en échec manquent, avec un journal.
    """
    try:
        settings = await async_load_settings(hass, entry.entry_id)
        notifier = Notifier(hass, entry.entry_id, settings)
        # Enregistré avant le démarrage : arrêté au déchargement même s'il a échoué à moitié.
        hass.data.setdefault(DATA_NOTIFIERS, {})[entry.entry_id] = notifier
        notifier.start(entry.runtime_data)
    except Exception:  # noqa: BLE001 - le robot reste utilisable
        LOGGER.exception("Dreame Control : notifications non préparées pour %s", entry.title)
    # Indépendant des notifications : une erreur de l'un ne prive pas de l'autre.
    try:
        task = TaskPasses(hass, entry.entry_id)
        hass.data.setdefault(DATA_TASKS, {})[entry.entry_id] = task
        task.start()
    except Exception:  # noqa: BLE001 - le robot reste utilisable
        LOGGER.exception("Dreame Control : suivi des passages non préparé pour %s", entry.title)
    try:
        if DATA_ASSIST not in hass.data:
            hass.data[DATA_ASSIST] = async_setup_assist(hass)
    except Exception:  # noqa: BLE001 - le robot reste utilisable
        LOGGER.exception("Dreame Control : phrases Assist non préparées")


@callback
def async_unload_entry_control(hass: HomeAssistant, entry: ConfigEntry) -> None:
    notifier = hass.data.get(DATA_NOTIFIERS, {}).pop(entry.entry_id, None)
    if notifier:
        notifier.stop()
    if task := hass.data.get(DATA_TASKS, {}).pop(entry.entry_id, None):
        task.stop()
    forget_edit_lock(hass, entry.entry_id)
    # Les cartes ouvertes se réabonneront au nouveau coordinateur.
    for reload in list(hass.data.get(DATA_STREAMS, {}).pop(entry.entry_id, ())):
        reload()


async def async_remove_entry_control(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Appareil supprimé : ses réglages, son historique de zones, sa bascule, son image de fond, ses
    zones de nettoyage et ses messages dans la cloche de HA aussi."""
    prefix = f"{DOMAIN}_{entry.unique_id}_".lower()
    for notification_id in list(hass.data.get(persistent_notification.DOMAIN) or ()):
        if notification_id.lower().startswith(prefix):
            persistent_notification.async_dismiss(hass, notification_id)
    await async_remove_settings(hass, entry.entry_id)
    await async_remove_history(hass, entry.entry_id)
    await async_remove_migration(hass, entry.entry_id)
    await async_remove_local_map(hass, entry.entry_id)
