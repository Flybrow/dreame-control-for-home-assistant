"""Messages de nos robots dans la cloche de Home Assistant : suivis, pour partir avec l'appareil supprimé.

La liste des messages n'est pas publique ; HA annonce en revanche chaque ajout et chaque retrait."""

from __future__ import annotations

from homeassistant.components.persistent_notification import Notification, UpdateType, async_dismiss, async_register_callback
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN

DATA_MESSAGES = f"{DOMAIN}_messages"


@callback
def async_follow_messages(hass: HomeAssistant) -> None:
    """Retient les identifiants de nos messages affichés (une fois, tant que HA tourne)."""
    shown: set[str] = hass.data.setdefault(DATA_MESSAGES, set())

    @callback
    def changed(update: UpdateType, messages: dict[str, Notification]) -> None:
        ours = {message_id for message_id in messages if message_id.startswith(f"{DOMAIN}_")}
        if update is UpdateType.REMOVED:
            shown.difference_update(ours)
        else:
            shown.update(ours)

    async_register_callback(hass, changed)


@callback
def async_dismiss_messages(hass: HomeAssistant, robot: str) -> None:
    """Retire les messages d'un robot, désigné par l'identifiant unique de son entrée."""
    prefix = f"{DOMAIN}_{robot}_".lower()
    for message_id in [m for m in hass.data.get(DATA_MESSAGES, ()) if m.lower().startswith(prefix)]:
        async_dismiss(hass, message_id)
