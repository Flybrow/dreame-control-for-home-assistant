"""Bascule depuis Dreame Vacuum : reprise des identifiants et personnalisations."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from homeassistant.components.homeassistant.exposed_entities import (
    async_expose_entity,
    async_listen_entity_updates,
    async_should_expose,
)
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er, label_registry as lr
from homeassistant.setup import async_setup_component

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import migration

from .ha_tools import MockConfigEntry

MAC = "AA:BB:CC:DD:EE:01"


async def _setup(hass):
    old_entry = MockConfigEntry(domain="dreame_vacuum", unique_id=MAC.lower(), title="Dreame D10 Plus")
    new_entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="DreameBot D10 Plus")
    old_entry.add_to_hass(hass)
    new_entry.add_to_hass(hass)
    reg = er.async_get(hass)
    reg.async_get_or_create("vacuum", "dreame_vacuum", f"{MAC}_dreame_vacuum", config_entry=old_entry, suggested_object_id="robot")
    reg.async_get_or_create("sensor", "dreame_vacuum", f"{MAC}_battery_level", config_entry=old_entry, suggested_object_id="robot_battery")
    reg.async_update_entity("sensor.robot_battery", name="Batterie aspi", icon="mdi:battery")
    reg.async_get_or_create("vacuum", DOMAIN, f"{MAC}_{DOMAIN}", config_entry=new_entry, suggested_object_id="robot_2")
    reg.async_get_or_create("sensor", DOMAIN, f"{MAC}_battery_level", config_entry=new_entry, suggested_object_id="robot_battery_2")
    return old_entry, new_entry


def _coordinator():
    return SimpleNamespace(device=SimpleNamespace(mac=MAC))


async def test_plan_matches_entities(hass):
    _, new_entry = await _setup(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        plan = migration._plan(hass, new_entry.entry_id)
    assert plan["available"]
    assert {(r["from"], r["to"]) for r in plan["renames"]} == {
        ("vacuum.robot_2", "vacuum.robot"),
        ("sensor.robot_battery_2", "sensor.robot_battery"),
    }


async def test_run_renames_and_keeps_customizations(hass, hass_ws_client):
    old_entry, new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["renamed"] == 2
    reg = er.async_get(hass)
    battery = reg.async_get("sensor.robot_battery")
    assert battery.platform == DOMAIN
    assert battery.name == "Batterie aspi"
    assert battery.icon == "mdi:battery"
    assert reg.async_get("vacuum.robot").platform == DOMAIN
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is None


async def test_run_resumes_after_interruption(hass, hass_ws_client):
    old_entry, new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    real_apply = migration._apply
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        # Arrêt brutal juste après la suppression de Dreame Vacuum.
        with patch.object(migration, "_apply", side_effect=RuntimeError("stop")):
            await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
            assert not (await client.receive_json())["success"]
        assert hass.config_entries.async_get_entry(old_entry.entry_id) is None
        await client.send_json({"id": 2, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        plan = (await client.receive_json())["result"]
        assert plan["available"] and plan["resume"]
        with patch.object(migration, "_apply", side_effect=real_apply):
            await client.send_json({"id": 3, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
            msg = await client.receive_json()
    assert msg["success"], msg
    battery = er.async_get(hass).async_get("sensor.robot_battery")
    assert battery.platform == DOMAIN
    assert battery.name == "Batterie aspi"


async def test_partial_failure_keeps_resume_plan(hass, hass_ws_client):
    old_entry, new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    reg = er.async_get(hass)
    real_update = reg.async_update_entity

    def update(entity_id, **kwargs):
        # Identifiant visé encore occupé (Dreame Vacuum mal déchargé) : échec pour la batterie.
        if kwargs.get("new_entity_id") == "sensor.robot_battery":
            raise ValueError("Entity with this ID is already registered")
        return real_update(entity_id, **kwargs)

    with patch.object(migration, "get_coordinator", return_value=_coordinator()), patch.object(
        reg, "async_update_entity", side_effect=update
    ):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"]["renamed"] == 1 and len(msg["result"]["failed"]) == 1
    # Le plan reste, réduit à l'entité restante : la bascule pourra être terminée plus tard.
    pending = await migration._store(hass, new_entry.entry_id).async_load()
    assert [r["to"] for r in pending["renames"]] == ["sensor.robot_battery"]
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"] and not msg["result"]["failed"]
    assert await migration._store(hass, new_entry.entry_id).async_load() is None
    assert reg.async_get("sensor.robot_battery").platform == DOMAIN


@pytest.mark.parametrize("exposed", [True, False])
async def test_run_keeps_aliases_and_assist_exposure(hass, hass_ws_client, exposed):
    """L'exposition choisie sous Dreame Vacuum est reprise, et les assistants en sont prévenus : les phrases
    de Dreame Control suivent aussitôt, sans attendre un changement d'état du robot."""
    assert await async_setup_component(hass, "homeassistant", {})
    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("vacuum.robot", aliases=["aspirateur"])
    async_expose_entity(hass, "conversation", "vacuum.robot", exposed)
    async_expose_entity(hass, "conversation", "vacuum.robot_2", not exposed)
    told = []
    async_listen_entity_updates(
        hass, "conversation", lambda: told.append(async_should_expose(hass, "conversation", "vacuum.robot"))
    )
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    vacuum = reg.async_get("vacuum.robot")
    assert vacuum.platform == DOMAIN
    assert "aspirateur" in vacuum.aliases
    assert vacuum.options["conversation"]["should_expose"] is exposed
    assert told == [exposed]


async def test_resume_reapplies_options_after_failure(hass, hass_ws_client):
    # 1er essai : le renommage réussit mais l'exposition à Assist échoue. À la reprise,
    # l'entité est déjà renommée : ses options doivent quand même être appliquées.
    assert await async_setup_component(hass, "homeassistant", {})
    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity_options("vacuum.robot", "conversation", {"should_expose": True})
    migration.register(hass)
    client = await hass_ws_client(hass)
    real_options = reg.async_update_entity_options
    with patch.object(migration, "get_coordinator", return_value=_coordinator()), patch.object(
        reg, "async_update_entity_options", side_effect=OSError("panne passagère")
    ):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    # Désignée par son identifiant définitif : elle le porte déjà.
    assert [f["entity"] for f in msg["result"]["failed"]] == ["vacuum.robot"]
    assert reg.async_get("vacuum.robot").platform == DOMAIN
    with patch.object(migration, "get_coordinator", return_value=_coordinator()), patch.object(
        reg, "async_update_entity_options", side_effect=real_options
    ):
        await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"] and not msg["result"]["failed"], msg
    assert reg.async_get("vacuum.robot").options.get("conversation", {}).get("should_expose") is True
    assert await migration._store(hass, new_entry.entry_id).async_load() is None


async def test_refused_customization_does_not_keep_the_entity_from_its_identifier(hass, hass_ws_client):
    """Personnalisation refusée par Home Assistant : l'identifiant d'origine est repris quand même
    (automatisations et tableaux de bord l'utilisent), et la bascule peut être terminée ensuite."""
    _old_entry, new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    reg = er.async_get(hass)
    real_update = reg.async_update_entity

    def update(entity_id, **kwargs):
        if "icon" in kwargs:
            raise ValueError("refusé")
        return real_update(entity_id, **kwargs)

    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        with patch.object(reg, "async_update_entity", side_effect=update):
            await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
            msg = await client.receive_json()
        assert msg["result"] == {"renamed": 1, "failed": [{"entity": "sensor.robot_battery", "error": "refusé"}]}
        assert reg.async_get("sensor.robot_battery").platform == DOMAIN
        await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["result"] == {"renamed": 1, "failed": []}
    assert reg.async_get("sensor.robot_battery").icon == "mdi:battery"


@pytest.mark.parametrize("chosen", [None, "dreame_vacuum", DOMAIN], ids=["aucune", "ancien appareil", "nouvel appareil"])
async def test_area_of_the_vacuum_goes_to_its_device(hass, hass_ws_client, chosen):
    """Pièce choisie pour l'aspirateur de Dreame Vacuum, qui a un nom à lui (celui de l'appareil après une
    espace). Le nôtre porte celui de son appareil : HA refuse de lui donner une pièce, et avec elle toutes
    ses personnalisations. Elle va à l'appareil, sauf s'il en a déjà une."""
    old_entry, new_entry = await _setup(hass)
    reg, devices, areas = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
    room, hall = areas.async_create("Salon"), areas.async_create("Entrée")
    ours = {}
    for entry, domain, vacuum, name in (
        (old_entry, "dreame_vacuum", "vacuum.robot", " D10 Plus"),
        (new_entry, DOMAIN, "vacuum.robot_2", None),
    ):
        ours[domain] = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, MAC)}, name="D10 Plus")
        reg.async_update_entity(vacuum, device_id=ours[domain].id, original_name=name, has_entity_name=name is None)
    if chosen:
        devices.async_update_device(ours[chosen].id, area_id=hall.id)
    reg.async_update_entity("vacuum.robot", area_id=room.id, icon="mdi:robot")
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["result"] == {"renamed": 2, "failed": []}
    vacuum = reg.async_get("vacuum.robot")
    assert (vacuum.platform, vacuum.icon, vacuum.area_id) == (DOMAIN, "mdi:robot", None)
    assert devices.async_get(ours[DOMAIN].id).area_id == (hall.id if chosen else room.id)


async def test_area_of_a_named_entity_is_kept(hass, hass_ws_client):
    old_entry, new_entry = await _setup(hass)
    reg, devices = er.async_get(hass), dr.async_get(hass)
    room = ar.async_get(hass).async_create("Salon")
    for entry, domain, sensor in (
        (old_entry, "dreame_vacuum", "sensor.robot_battery"),
        (new_entry, DOMAIN, "sensor.robot_battery_2"),
    ):
        device = devices.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, MAC)}, name="D10 Plus")
        reg.async_update_entity(sensor, device_id=device.id, original_name="Batterie", has_entity_name=True)
    reg.async_update_entity("sensor.robot_battery", area_id=room.id)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["result"] == {"renamed": 2, "failed": []}
    assert reg.async_get("sensor.robot_battery").area_id == room.id
    assert device.area_id is None


async def test_removed_voice_alias_stays_removed(hass, hass_ws_client):
    """Nom de l'entité retiré de ses alias vocaux sous Dreame Vacuum : il revenait à la bascule."""
    _old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("vacuum.robot", aliases=[])
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        assert (await client.receive_json())["result"] == {"renamed": 2, "failed": []}
    assert reg.async_get("vacuum.robot").aliases == []
    # Jamais touchés : Home Assistant garde le nom calculé.
    assert reg.async_get("sensor.robot_battery").aliases == [er.COMPUTED_NAME]


async def test_run_keeps_only_user_choices_for_disabled_and_hidden(hass, hass_ws_client):
    """Désactivée parce que Dreame Vacuum l'était : ne doit pas le rester après la bascule."""
    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("vacuum.robot", disabled_by=er.RegistryEntryDisabler.CONFIG_ENTRY)
    reg.async_update_entity("sensor.robot_battery", disabled_by=er.RegistryEntryDisabler.USER, hidden_by=er.RegistryEntryHider.USER)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    assert reg.async_get("vacuum.robot").disabled_by is None
    battery = reg.async_get("sensor.robot_battery")
    assert battery.disabled_by is er.RegistryEntryDisabler.USER
    assert battery.hidden_by is er.RegistryEntryHider.USER


async def test_run_enables_entity_the_user_had_enabled(hass, hass_ws_client):
    """Capteur désactivé par défaut, activé par l'utilisateur sous Dreame Vacuum : la
    nouvelle entité (désactivée par défaut par l'intégration) est réactivée. Classe
    « Afficher comme » et catégories reprises."""
    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("sensor.robot_battery_2", disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    reg.async_update_entity("sensor.robot_battery", device_class="power_factor", categories={"helpers": "cat1"})
    # Désactivée par l'intégration des deux côtés (jamais activée) : reste désactivée.
    reg.async_update_entity("vacuum.robot", disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    reg.async_update_entity("vacuum.robot_2", disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    battery = reg.async_get("sensor.robot_battery")
    assert battery.platform == DOMAIN
    assert battery.disabled_by is None
    assert battery.device_class == "power_factor"
    assert battery.categories == {"helpers": "cat1"}
    assert reg.async_get("vacuum.robot").disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_double_run_reports_already_running(hass, hass_ws_client):
    _, new_entry = await _setup(hass)
    hass.data.setdefault(migration.DATA_RUNNING, set()).add(new_entry.entry_id)
    migration.register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
    msg = await client.receive_json()
    # Code dédié : « busy » était traduit par « une autre modification de carte est en cours ».
    assert msg["error"]["code"] == "already_running"


async def test_plan_matches_by_platform_and_suffix(hass):
    # Même suffixe sur deux plateformes (self_clean en bouton ET en interrupteur) :
    # chacune doit être reprise ; le suffixe seul en écraserait une.
    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    for platform in ("button", "switch"):
        reg.async_get_or_create(platform, "dreame_vacuum", f"{MAC}_self_clean", config_entry=old_entry, suggested_object_id=f"robot_self_clean_{platform}")
        reg.async_get_or_create(platform, DOMAIN, f"{MAC}_self_clean", config_entry=new_entry, suggested_object_id=f"robot_self_clean_{platform}_2")
    # Sans équivalent : listé par son identifiant d'entité.
    reg.async_get_or_create("number", "dreame_vacuum", f"{MAC}_drying_time", config_entry=old_entry, suggested_object_id="robot_drying")
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        plan = migration._plan(hass, new_entry.entry_id)
    pairs = {(r["from"], r["to"]) for r in plan["renames"]}
    assert ("button.robot_self_clean_button_2", "button.robot_self_clean_button") in pairs
    assert ("switch.robot_self_clean_switch_2", "switch.robot_self_clean_switch") in pairs
    assert plan["unmatched"] == ["number.robot_drying"]


async def test_device_customization_failure_is_reported_not_raised(hass):
    """Personnalisation de l'appareil refusée : rendue dans le compte rendu (comme une entité),
    sans interrompre la bascule ni empêcher l'enregistrement du plan de reprise."""
    _old, new_entry = await _setup(hass)
    devices = dr.async_get(hass)
    devices.async_get_or_create(config_entry_id=new_entry.entry_id, identifiers={(DOMAIN, MAC)}, name="D10 Plus")
    pending = {"renames": [], "custom": {"entities": {}, "device": {"name_by_user": "Aspi"}}}
    with patch.object(devices, "async_update_device", side_effect=ValueError("refusé")):
        done, failed = migration._apply(hass, new_entry.entry_id, pending)
    assert done == []
    assert failed == [{"entity": "D10 Plus", "error": "refusé"}]


async def test_refused_device_name_leaves_nothing_to_resume(hass, hass_ws_client):
    """Toutes les entités renommées, nom de l'appareil refusé : dit, mais aucune reprise proposée
    (« 0 entité à renommer », avec un bouton qui ne s'allume jamais)."""
    old_entry, new_entry = await _setup(hass)
    devices = dr.async_get(hass)
    old = devices.async_get_or_create(config_entry_id=old_entry.entry_id, identifiers={("dreame_vacuum", MAC)}, name="Dreame D10 Plus")
    devices.async_update_device(old.id, name_by_user="Aspi")
    devices.async_get_or_create(config_entry_id=new_entry.entry_id, identifiers={(DOMAIN, MAC)}, name="D10 Plus")
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        with patch.object(devices, "async_update_device", side_effect=ValueError("refusé")):
            await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
            msg = await client.receive_json()
        assert msg["result"] == {"renamed": 2, "failed": [{"entity": "D10 Plus", "error": "refusé"}]}
        await client.send_json({"id": 2, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        assert (await client.receive_json())["result"] == {"available": False}


async def test_pending_switch_resumed_without_dreame_vacuum(hass, hass_ws_client, hass_storage):
    """Dreame Vacuum déjà supprimé (HA arrêté au milieu de la bascule) : le plan enregistré
    est proposé en reprise puis appliqué ; terminé, il est effacé."""
    new_entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="DreameBot D10 Plus")
    new_entry.add_to_hass(hass)
    reg = er.async_get(hass)
    reg.async_get_or_create("sensor", DOMAIN, f"{MAC}_battery_level", config_entry=new_entry, suggested_object_id="robot_battery_2")
    pending = {
        "source_title": "Dreame D10 Plus",
        "renames": [{"key": "sensor.battery_level", "from": "sensor.robot_battery_2", "to": "sensor.robot_battery"}],
        "custom": {"entities": {"sensor.robot_battery": {"name": "Batterie aspi", "icon": "mdi:battery"}}, "device": None},
    }
    await migration._store(hass, new_entry.entry_id).async_save(pending)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        plan = (await client.receive_json())["result"]
        assert plan["available"] and plan["resume"]
        assert plan["source_title"] == "Dreame D10 Plus"
        assert plan["renames"] == pending["renames"]
        await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {"renamed": 1, "failed": []}
    battery = reg.async_get("sensor.robot_battery")
    assert battery.platform == DOMAIN
    assert battery.name == "Batterie aspi"
    assert f"{DOMAIN}.migration.{new_entry.entry_id}" not in hass_storage


async def test_empty_resume_of_an_older_version_is_forgotten(hass, hass_ws_client, hass_storage):
    """Reprise enregistrée par une version d'avant la 1.7.3 pour le seul nom de l'appareil, refusé : elle
    restait proposée à chaque affichage, « 0 entité à renommer », avec un bouton qui ne s'allume jamais."""
    new_entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="DreameBot D10 Plus")
    new_entry.add_to_hass(hass)
    await migration._store(hass, new_entry.entry_id).async_save(
        {"source_title": "Dreame D10 Plus", "renames": [], "custom": {"entities": {}, "device": {"name_by_user": "Aspi"}}}
    )
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        assert (await client.receive_json())["result"] == {"available": False}
    assert f"{DOMAIN}.migration.{new_entry.entry_id}" not in hass_storage


async def test_nothing_pending_without_dreame_vacuum(hass, hass_ws_client):
    """Ni Dreame Vacuum ni bascule en attente : plan indisponible, lancement refusé
    (not_found) sans rien renommer."""
    new_entry = MockConfigEntry(domain=DOMAIN, unique_id=MAC.lower(), title="DreameBot D10 Plus")
    new_entry.add_to_hass(hass)
    reg = er.async_get(hass)
    reg.async_get_or_create("sensor", DOMAIN, f"{MAC}_battery_level", config_entry=new_entry, suggested_object_id="robot_battery_2")
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        plan = (await client.receive_json())["result"]
        assert plan == {"available": False}
        await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["error"]["code"] == "not_found"
    assert reg.async_get("sensor.robot_battery_2") is not None
    assert migration.DATA_RUNNING not in hass.data or new_entry.entry_id not in hass.data[migration.DATA_RUNNING]


# --- Robot inconnu, valeurs des personnalisations ---------------------------------


async def test_plan_and_run_for_unknown_device(hass, hass_ws_client):
    """Robot non chargé : not_found pour le plan comme pour la bascule, rien supprimé, et la
    bascule ne reste pas marquée « en cours »."""
    old_entry, _new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "dreame_control/migration/plan", "entry_id": "absent"})
    msg = await client.receive_json()
    assert msg["error"] == {"code": "not_found", "message": "Unknown device"}
    await client.send_json({"id": 2, "type": "dreame_control/migration/run", "entry_id": "absent"})
    msg = await client.receive_json()
    assert msg["error"] == {"code": "not_found", "message": "Unknown device"}
    assert hass.config_entries.async_get_entry(old_entry.entry_id) is not None
    assert "absent" not in hass.data[migration.DATA_RUNNING]


def test_changes_keep_only_set_values_in_registry_types():
    """Valeurs vides ignorées (sauf les alias vocaux : retirés par l'utilisateur) ; étiquettes en
    ensemble, masquage et désactivation en énumérations."""
    changes = migration._changes(
        {
            "name": "Batterie",
            "icon": None,
            "labels": ["cuisine", "robot"],
            "hidden_by": "user",
            "disabled_by": "user",
            "categories": {},
            "aliases": [],
            "options": {"sensor": {"precision": 1}},
            "enabled": False,
        }
    )
    assert changes == {
        "name": "Batterie",
        "labels": {"cuisine", "robot"},
        "hidden_by": er.RegistryEntryHider.USER,
        "disabled_by": er.RegistryEntryDisabler.USER,
        "aliases": [],
    }


async def test_customizations_skip_entities_already_gone(hass):
    """Entité d'origine déjà absente du registre : rien à reprendre pour elle (pas d'erreur)."""
    old_entry, new_entry = await _setup(hass)
    plan = {"renames": [{"from": "sensor.robot_battery_2", "to": "sensor.disparue"}], "source_entry_id": old_entry.entry_id}
    assert migration._customizations(hass, plan) == {"entities": {}, "device": None}


async def test_device_labels_taken_over(hass, hass_ws_client):
    """Étiquettes et pièce de l'appareil Dreame Vacuum reprises sur celui de Dreame Control."""
    old_entry, new_entry = await _setup(hass)
    devices = dr.async_get(hass)
    old_device = devices.async_get_or_create(config_entry_id=old_entry.entry_id, identifiers={("dreame_vacuum", MAC)})
    label = lr.async_get(hass).async_create("Étage").label_id
    devices.async_update_device(old_device.id, labels={label}, name_by_user="Aspi")
    new_device = devices.async_get_or_create(config_entry_id=new_entry.entry_id, identifiers={(DOMAIN, MAC)})
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    updated = devices.async_get(new_device.id)
    assert updated.labels == {label}
    assert updated.name_by_user == "Aspi"


async def test_switch_after_dreame_vacuum_was_disabled(hass, hass_ws_client):
    """Dreame Vacuum désactivée d'abord (pour éviter les doublons), puis remplacée : ses entités
    sont désactivées avec elle. Celles que l'utilisateur utilisait restaient désactivées après."""
    from homeassistant.config_entries import ConfigEntryDisabler

    old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("sensor.robot_battery_2", disabled_by=er.RegistryEntryDisabler.INTEGRATION)
    await hass.config_entries.async_set_disabled_by(old_entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert reg.async_get("sensor.robot_battery").disabled_by is er.RegistryEntryDisabler.CONFIG_ENTRY
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
    assert msg["success"], msg
    battery = reg.async_get("sensor.robot_battery")
    assert battery.platform == DOMAIN
    assert battery.disabled_by is None


async def test_switch_touches_only_the_same_robot(hass, hass_ws_client):
    """Deux robots dans Dreame Vacuum : la bascule de l'un ne supprime pas l'autre (configuration et
    entités perdues) ; sans le même robot, rien n'est proposé."""
    other = MockConfigEntry(domain="dreame_vacuum", unique_id="aa:bb:cc:dd:ee:02", title="Autre robot")
    other.add_to_hass(hass)  # premier de la liste
    old_entry, new_entry = await _setup(hass)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        msg = await client.receive_json()
        assert msg["success"], msg
        assert hass.config_entries.async_get_entry(old_entry.entry_id) is None
        assert hass.config_entries.async_get_entry(other.entry_id) is not None
        # Il ne reste que l'autre robot : rien à basculer pour celui-ci.
        await client.send_json({"id": 2, "type": "dreame_control/migration/plan", "entry_id": new_entry.entry_id})
        assert (await client.receive_json())["result"] == {"available": False}


async def test_entity_hidden_by_dreame_vacuum_is_visible_again(hass, hass_ws_client):
    """Masquée par l'intégration (pas par l'utilisateur) : visible après la bascule."""
    _old_entry, new_entry = await _setup(hass)
    reg = er.async_get(hass)
    reg.async_update_entity("sensor.robot_battery", hidden_by=er.RegistryEntryHider.INTEGRATION)
    migration.register(hass)
    client = await hass_ws_client(hass)
    with patch.object(migration, "get_coordinator", return_value=_coordinator()):
        await client.send_json({"id": 1, "type": "dreame_control/migration/run", "entry_id": new_entry.entry_id})
        assert (await client.receive_json())["success"]
    assert reg.async_get("sensor.robot_battery").hidden_by is None
