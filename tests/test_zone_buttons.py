"""Boutons des zones enregistrées, sur une vraie plateforme de HA."""

from pytest_homeassistant_custom_component.common import MockEntityPlatform

from homeassistant.helpers import entity_registry as er

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control import local_map, zone_buttons
from tests.test_cleaning_zones import SOFA, FakeCoordinator, _device, _setup


async def _real_buttons(hass, entry, device):
    """Boutons ajoutés par une vraie plateforme de HA (registre, états, nom traduit)."""
    platform = MockEntityPlatform(hass, domain="button", platform_name=DOMAIN)
    platform.config_entry = entry
    await platform.platform_data.async_load_translations()
    batches = []

    def add(entities):
        batches.append(list(entities))
        hass.async_create_task(platform.async_add_entities(entities))

    await zone_buttons.async_setup_zone_buttons(hass, entry, FakeCoordinator(device), add)
    await hass.async_block_till_done()
    return batches


async def test_renamed_zone_renames_its_button(hass):
    """Zone renommée : le nom affiché du bouton change aussitôt (HA garde sinon l'ancien en cache)."""
    device = _device()
    entry, _calls = await _setup(hass, device)
    await _real_buttons(hass, entry, device)
    entity_id = er.async_get(hass).async_get_entity_id("button", DOMAIN, f"aa:bb_cleaning_zone_{SOFA['id']}")
    assert "Canapé" in hass.states.get(entity_id).name
    await local_map.get_local_map(hass, entry.entry_id).async_set_zones(3, [{**SOFA, "name": "Fauteuil"}])
    await hass.async_block_till_done()
    assert "Fauteuil" in hass.states.get(entity_id).name


async def test_only_buttons_of_removed_zones_leave_the_registry(hass):
    """Boutons du robot (réinitialiser le filtre…) : jamais retirés avec une zone, sinon leurs
    réglages (nom, pièce, tableaux de bord) seraient perdus à chaque démarrage."""
    device = _device()
    entry, _calls = await _setup(hass, device)
    registry = er.async_get(hass)
    reset = registry.async_get_or_create("button", DOMAIN, "aa:bb_reset_filter", config_entry=entry)
    await _real_buttons(hass, entry, device)
    await local_map.get_local_map(hass, entry.entry_id).async_set_zones(3, [])
    await hass.async_block_till_done()
    assert registry.async_get_entity_id("button", DOMAIN, f"aa:bb_cleaning_zone_{SOFA['id']}") is None
    assert registry.async_get(reset.entity_id) is not None


async def test_unloaded_robot_adds_no_more_buttons(hass):
    """Robot rechargé : l'ancienne écoute est retirée (sinon chaque nouvelle zone serait ajoutée
    autant de fois qu'il y a eu de rechargements, avec une erreur d'identifiant en double)."""
    device = _device()
    entry, _calls = await _setup(hass, device)
    batches = await _real_buttons(hass, entry, device)
    assert [len(batch) for batch in batches] == [2]
    await entry._async_process_on_unload(hass)
    await local_map.get_local_map(hass, entry.entry_id).async_set_zones(3, [SOFA, {**SOFA, "id": "f0f0f0", "name": "Fauteuil"}])
    await hass.async_block_till_done()
    assert len(batches) == 1
