"""Commandes WebSocket utilisées par le panneau et la carte Lovelace."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from ..const import CONF_ICON_SET
from . import editor_api, maps_api, migration, robot_schedules
from .const import DATA_STREAMS
from .devices import DeviceNotFound, describe_devices, may_read, readable_coordinator
from .map_stream import RELOAD, async_subscribe, build_payload
from .native_map import NoMapCamera, async_subscribe_native
from .settings import DEFAULTS, get_settings
from .ws_util import error_text, log_failure, send_unknown_device, ws_guard

ERR_NOT_FOUND = "not_found"


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_devices)
    websocket_api.async_register_command(hass, ws_subscribe_map)
    websocket_api.async_register_command(hass, ws_subscribe_native)
    websocket_api.async_register_command(hass, ws_error_info)
    websocket_api.async_register_command(hass, ws_history_map)
    editor_api.register(hass)
    maps_api.register(hass)
    migration.register(hass)
    robot_schedules.register(hass)


@websocket_api.websocket_command({vol.Required("type"): "dreame_control/devices"})
@callback
def ws_devices(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Appareils que l'utilisateur peut voir, avec le seuil d'usure choisi pour chacun : les autres
    réglages sont réservés aux administrateurs, mais tous voient les consommables à remplacer."""
    devices = [d for d in describe_devices(hass) if may_read(hass, connection.user, d["entry_id"])]
    for device in devices:
        settings = get_settings(hass, device["entry_id"])
        device["wear_threshold"] = (settings.data if settings else DEFAULTS)["consumable_threshold"]
    connection.send_result(msg["id"], devices)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "dreame_control/map/subscribe",
        vol.Required("entry_id"): str,
        # Envoyé (toujours 0) par une page ouverte avant la 1.7.3 : ignoré.
        vol.Remove("map_index"): object,
    }
)
@callback
def ws_subscribe_map(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Carte en direct (envoyée quand elle change)."""
    try:
        coordinator = readable_coordinator(hass, connection, msg["entry_id"])
    except DeviceNotFound:
        send_unknown_device(connection, msg["id"])
        return
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    icon_set = entry.options.get(CONF_ICON_SET, 0) if entry else 0
    _open_stream(
        hass,
        connection,
        msg,
        lambda send: async_subscribe(hass, msg["entry_id"], coordinator, icon_set, send),
    )


@websocket_api.websocket_command(
    {vol.Required("type"): "dreame_control/map/native/subscribe", vol.Required("entry_id"): str}
)
@callback
def ws_subscribe_native(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Image native de la carte en direct, sans robot ni trajet (envoyée quand elle change)."""
    try:
        coordinator = readable_coordinator(hass, connection, msg["entry_id"])
    except DeviceNotFound:
        send_unknown_device(connection, msg["id"])
        return
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    options = dict(entry.options) if entry else {}
    _open_stream(
        hass,
        connection,
        msg,
        lambda send: async_subscribe_native(hass, msg["entry_id"], coordinator, options, send),
    )


@callback
def _open_stream(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    subscribe: Callable[[Callable[[str], None]], Callable[[], None]],
) -> None:
    """Abonnement à un flux partagé : messages déjà sérialisés, réabonnement au rechargement."""
    msg_id = msg["id"]

    @callback
    def send(payload: str) -> None:
        # Message déjà sérialisé : on évite de redécoder la carte.
        connection.send_message('{"id":%d,"type":"event","event":%s}' % (msg_id, payload))

    @callback
    def reload() -> None:
        # L'appareil est rechargé (options modifiées) : le client doit se réabonner.
        stop()
        connection.send_message('{"id":%d,"type":"event","event":%s}' % (msg_id, RELOAD))

    streams: dict[str, set] = hass.data.setdefault(DATA_STREAMS, {})

    try:
        unsubscribe = subscribe(send)
    except NoMapCamera:
        connection.send_error(msg_id, ERR_NOT_FOUND, "No map camera")
        return
    except Exception as err:  # noqa: BLE001 - carte illisible : le client réessaiera
        log_failure("abonnement à la carte impossible", err)
        connection.send_error(msg_id, "failed", error_text(err))
        return

    @callback
    def stop() -> None:
        unsubscribe()
        streams.get(msg["entry_id"], set()).discard(reload)

    streams.setdefault(msg["entry_id"], set()).add(reload)
    connection.subscriptions[msg_id] = stop
    connection.send_result(msg_id)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "dreame_control/map/history",
        vol.Required("entry_id"): str,
        vol.Required("index"): vol.All(int, vol.Range(min=1)),
        # Date exacte du nettoyage : l'index seul se décale si deux nettoyages
        # partagent la même minute (l'attribut du capteur est indexé à la minute).
        vol.Optional("ts"): vol.Coerce(float),
    }
)
@websocket_api.async_response
@ws_guard
async def ws_history_map(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Carte d'un nettoyage passé (1 = le plus récent), avec son trajet."""
    coordinator = readable_coordinator(hass, connection, msg["entry_id"])
    device = coordinator.device
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    icon_set = entry.options.get(CONF_ICON_SET, 0) if entry else 0

    ts = msg.get("ts")
    gone = object()

    def build() -> str | None | object:
        # Position résolue ET carte lue dans la même tâche : un nettoyage qui se termine entre
        # les deux décalerait la liste et ferait montrer la carte d'un autre nettoyage.
        index = history_index(device, msg["index"], ts)
        if index is None:
            return gone
        map_data = device.history_map(index)
        if not map_data:
            return None
        # Revérification : la carte lue porte la date du nettoyage demandé (l'amont la reprend).
        updated = getattr(map_data, "last_updated", None)
        if ts is not None and updated is not None and abs(updated - ts) >= 1:
            return gone
        return build_payload(coordinator, device.get_map_for_render(map_data), icon_set)

    payload = await hass.async_add_executor_job(build)
    if payload is gone:
        # Nettoyage daté qui n'est plus dans la liste : ne pas montrer la carte d'un autre.
        connection.send_error(msg["id"], ERR_NOT_FOUND, "This cleaning is no longer in the history")
        return
    if payload is None:
        connection.send_error(msg["id"], ERR_NOT_FOUND, "No map for this cleaning")
        return
    connection.send_message('{"id":%d,"type":"result","success":true,"result":%s}' % (msg["id"], payload))


def history_index(device, index: int, ts: float | None) -> int | None:
    """Position (1 = le plus récent) du nettoyage daté `ts` ; sans `ts`, `index`.

    `ts` fourni mais introuvable : None (jamais de repli sur la position, qui désignerait
    un autre nettoyage).
    """
    if ts is None:
        return index
    for position, item in enumerate(getattr(device.status, "_cleaning_history", None) or [], 1):
        if item.date is not None and abs(item.date.timestamp() - ts) < 1:
            return position
    return None


@websocket_api.websocket_command({vol.Required("type"): "dreame_control/error", vol.Required("entry_id"): str})
@callback
def ws_error_info(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Erreur en cours : illustration de la solution (PNG base64), s'il y en a une."""
    try:
        status = readable_coordinator(hass, connection, msg["entry_id"]).device.status
    except DeviceNotFound:
        send_unknown_device(connection, msg["id"])
        return
    connection.send_result(msg["id"], {"image": status.error_image})
