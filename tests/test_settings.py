"""Réglages Dreame Control : lecture et écriture réservées aux administrateurs."""

import pytest
from homeassistant.helpers import device_registry as dr

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import settings as settings_api
from custom_components.dreame_control.control.devices import robot_devices

from .ha_tools import MockConfigEntry


async def test_settings_admin_only(hass, hass_ws_client, hass_read_only_access_token):
    settings_api.register(hass)
    await settings_api.async_load_settings(hass, "entry")

    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": "dreame_control/settings/get", "entry_id": "entry"})
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "unauthorized"

    admin = await hass_ws_client(hass)
    await admin.send_json({"id": 1, "type": "dreame_control/settings/set", "entry_id": "entry", "settings": {"consumable_threshold": 15}})
    msg = await admin.receive_json()
    assert msg["success"], msg
    await admin.send_json({"id": 2, "type": "dreame_control/settings/get", "entry_id": "entry"})
    msg = await admin.receive_json()
    assert msg["result"]["settings"]["consumable_threshold"] == 15


async def test_save_quietly_logs_errors(hass, caplog):
    settings = await settings_api.async_load_settings(hass, "entry")

    async def fail():
        raise OSError("disk full")

    settings.async_save = fail
    await settings.async_save_quietly()
    assert "disk full" in caplog.text


async def test_failed_save_leaves_settings_unchanged(hass, hass_ws_client):
    """Erreur qui sort de Store.async_save (HA 2026.10 : OSError de os.makedirs, non
    convertie en WriteError). Un disque plein (WriteError) est intercepté par HA lui-même
    et n'arrive jamais ici : ce cas n'est pas testable ni détectable par l'intégration."""
    settings_api.register(hass)
    settings = await settings_api.async_load_settings(hass, "entry")

    async def fail():
        raise PermissionError("cannot create .storage directory")

    settings.async_save = fail
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/settings/set", "entry_id": "entry", "settings": {"consumable_threshold": 20}})
    msg = await client.receive_json()
    assert not msg["success"]
    assert settings.data["consumable_threshold"] == 10


async def test_invalid_settings_refused_and_storage_unchanged(hass, hass_ws_client, hass_storage):
    """Réglages invalides (seuil hors plage, type faux, clé inconnue) : invalid_format,
    rien de modifié ni en mémoire ni sur le disque."""
    from custom_components.dreame_control.const import DOMAIN

    settings_api.register(hass)
    settings = await settings_api.async_load_settings(hass, "entry")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/settings/set", "entry_id": "entry", "settings": {"consumable_threshold": 12}})
    assert (await client.receive_json())["success"]
    key = f"{DOMAIN}.settings.entry"
    saved = hass_storage[key]["data"]
    before = dict(settings.data)
    invalid = (
        {"consumable_threshold": 99},
        {"consumable_threshold": 20, "notify_error": "oui"},
        {"notify_targets": "mobile_app_phone"},
        {"inconnu": True},
    )
    for msg_id, changes in enumerate(invalid, 2):
        await client.send_json({"id": msg_id, "type": "dreame_control/settings/set", "entry_id": "entry", "settings": changes})
        msg = await client.receive_json()
        assert msg["error"]["code"] == "invalid_format", changes
    assert settings.data == before
    # Aucune écriture : le même contenu enregistré, pas une copie réécrite.
    assert hass_storage[key]["data"] is saved
    assert saved["settings"]["consumable_threshold"] == 12


async def test_settings_unknown_device(hass, hass_ws_client):
    settings_api.register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/settings/set", "entry_id": "absent", "settings": {}})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_found"


async def test_settings_get_unknown_device(hass, hass_ws_client):
    settings_api.register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/settings/get", "entry_id": "absent"})
    msg = await client.receive_json()
    assert msg["error"] == {"code": "not_found", "message": "Unknown device"}


async def test_settings_and_alerts_survive_a_restart(hass, hass_storage):
    """Réglages et consommables déjà signalés : relus au redémarrage de HA (sinon notifications
    perdues, ou les mêmes alertes renvoyées à chaque démarrage)."""
    settings = await settings_api.async_load_settings(hass, "entry")
    settings.data["notify_targets"] = ["mobile_app_phone"]
    settings.notified.add("filter_left")
    await settings.async_save()
    again = await settings_api.async_load_settings(hass, "entry")
    assert again is not settings
    assert again.data == {**settings_api.DEFAULTS, "notify_targets": ["mobile_app_phone"]}
    assert again.notified == {"filter_left"}


@pytest.mark.parametrize(
    ("choices", "kept"),
    [
        ({}, set()),
        ({"notify_targets": ["mobile_app_phone"]}, {"filter_left"}),
        ({"todo_entity": "todo.courses"}, {"filter_left"}),
        ({"notify_consumable": False}, {"filter_left"}),
    ],
    ids=["personne à prévenir", "téléphone", "liste", "alertes coupées"],
)
async def test_worn_part_told_to_nobody_is_not_kept_as_told(hass, choices, kept):
    """La 1.7.2 notait une pièce usée comme signalée même sans téléphone ni liste : ceux choisis ensuite
    n'en auraient jamais rien su. Alertes coupées : elle le reste, c'est une usure ancienne."""
    settings = await settings_api.async_load_settings(hass, "entry")
    settings.data.update(choices)
    settings.notified.add("filter_left")
    await settings.async_save()
    assert (await settings_api.async_load_settings(hass, "entry")).notified == kept


async def test_robot_devices_leave_out_the_other_robots_of_dreame_vacuum(hass):
    """Deux robots encore dans Dreame Vacuum : les automatisations de l'autre n'apparaissent pas
    dans le Planning de celui-ci."""
    mac = "AA:BB:CC:DD:EE:01"
    devices = dr.async_get(hass)
    ids = {}
    for name, domain, unique_id in (
        ("ours", DOMAIN, mac.lower()),
        ("same", "dreame_vacuum", mac.lower()),
        ("other", "dreame_vacuum", "aa:bb:cc:dd:ee:02"),
    ):
        entry = MockConfigEntry(domain=domain, unique_id=unique_id)
        entry.add_to_hass(hass)
        ids[name] = (entry.entry_id, devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, unique_id)}).id)
    assert [d.id for d in robot_devices(hass, ids["ours"][0], mac)] == [ids["ours"][1], ids["same"][1]]
