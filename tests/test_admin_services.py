"""Actions destructrices de l'aspirateur réservées aux administrateurs (control/admin_services.py)."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
import voluptuous as vol
import yaml
from homeassistant.core import Context
from homeassistant.exceptions import Unauthorized, UnknownUser
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import DATA_DOMAIN_PLATFORM_ENTITIES

from custom_components.dreame_control import services
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.control.admin_services import ADMIN_SERVICES
from custom_components.dreame_control.vacuum import DreameVacuum

PACKAGE = Path(__file__).parents[1] / "custom_components" / "dreame_control"

# Actions laissées à tous (nettoyer, déplacer le robot, réglages de nettoyage). Liste explicite :
# une action ajoutée par l'amont doit être classée ici ou dans ADMIN_SERVICES avant d'être publiée.
EVERYDAY_SERVICES = frozenset(
    {
        "update",
        "vacuum_clean_segment",
        "vacuum_clean_spot",
        "vacuum_clean_zone",
        "vacuum_follow_path",
        "vacuum_goto",
        "vacuum_remote_control_move_step",
        "vacuum_request_map",
        "vacuum_reset_consumable",
        "vacuum_select_map",
        "vacuum_set_cleaning_sequence",
        "vacuum_set_custom_carpet_cleaning",
        "vacuum_set_custom_cleaning",
        "vacuum_set_mop_type",
        "vacuum_start_shortcut",
    }
)


@pytest.fixture
def registered(hass):
    """Actions inscrites par services.py : nom → ce qui est demandé à Home Assistant."""
    asked = {}
    with patch.object(services, "async_register_platform_entity_service", lambda _hass, _domain, name, **how: asked.update({name: how})):
        services.async_setup_services(hass)
    return asked


def test_every_action_is_classified(registered):
    """Une action sortie de ADMIN_SERVICES, ou nouvelle en amont, serait sinon ouverte à tous sans alerte."""
    assert not ADMIN_SERVICES & EVERYDAY_SERVICES
    assert set(registered) == ADMIN_SERVICES | EVERYDAY_SERVICES, sorted(set(registered) ^ (ADMIN_SERVICES | EVERYDAY_SERVICES))
    assert {name for name, how in registered.items() if how["admin_only"]} == ADMIN_SERVICES


def test_every_action_has_its_method_on_the_right_entity(registered):
    assert {name: how["entity_domain"] for name, how in registered.items() if how["entity_domain"] != "vacuum"} == {"update": "camera"}
    for name, how in registered.items():
        assert name == "update" or hasattr(DreameVacuum, how["func"]), name


def test_the_map_to_delete_is_never_guessed(registered):
    # Annoncé facultatif, son absence donnait « int() argument must be… » (TypeError).
    schema = vol.Schema(registered["vacuum_delete_map"]["schema"])
    assert schema({"map_id": 3}) == {"map_id": 3}
    with pytest.raises(vol.Invalid):
        schema({})
    described = yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8"))
    assert described["vacuum_delete_map"]["fields"]["map_id"]["required"] is True


async def _member(hass):
    """Utilisateur ordinaire du foyer : non administrateur, mais peut commander les entités.
    (Le premier utilisateur créé devient propriétaire, donc administrateur : il en faut un avant.)"""
    if not await hass.auth.async_get_users():
        await hass.auth.async_create_user("Propriétaire")
    member = await hass.auth.async_create_user("Membre", group_ids=["system-users"])
    assert not member.is_admin
    return member


@pytest.fixture
def robot(hass):
    """Entité factice du robot, à laquelle Home Assistant remet les appels des vraies actions."""

    class Robot(Entity):
        _attr_should_poll = False
        entity_id = "vacuum.robot"
        async_delete_map = AsyncMock()
        async_clean_segment = AsyncMock()

    entity = Robot()
    entity.hass = hass
    hass.data[DATA_DOMAIN_PLATFORM_ENTITIES] = {("vacuum", DOMAIN): {entity.entity_id: entity}}
    services.async_setup_services(hass)
    return entity


async def _call(hass, action, user_id, **data):
    target = {"entity_id": "vacuum.robot"}
    await hass.services.async_call(DOMAIN, action, {**target, **data}, blocking=True, context=Context(user_id=user_id))


async def test_non_admin_user_is_refused(hass, robot):
    member = await _member(hass)
    with pytest.raises(Unauthorized):
        await _call(hass, "vacuum_delete_map", member.id, map_id=3)
    robot.async_delete_map.assert_not_called()
    # Action de tous les jours : permise.
    await _call(hass, "vacuum_clean_segment", member.id, segments=[1])
    robot.async_clean_segment.assert_awaited_once_with(segments=[1])


async def test_admin_user_and_automations_are_allowed(hass, robot, hass_admin_user):
    for user_id in (hass_admin_user.id, None):
        robot.async_delete_map.reset_mock()
        await _call(hass, "vacuum_delete_map", user_id, map_id=3)
        robot.async_delete_map.assert_awaited_once_with(map_id=3)


async def test_unknown_user_is_refused(hass, robot):
    """Utilisateur introuvable (supprimé, jeton d'un autre système) : refus, action non lancée."""
    with pytest.raises(UnknownUser):
        await _call(hass, "vacuum_delete_map", "0123456789abcdef0123456789abcdef", map_id=3)
    robot.async_delete_map.assert_not_called()


async def test_raw_send_command_needs_an_admin(hass, hass_admin_user):
    """vacuum.send_command (action de HA) envoie une commande brute, comme vacuum_set_property : mêmes droits."""
    member = await _member(hass)
    for user_id, refusal in ((member.id, Unauthorized), ("0123456789abcdef0123456789abcdef", UnknownUser), (hass_admin_user.id, None), (None, None)):
        entity = SimpleNamespace(hass=hass, _context=Context(user_id=user_id), _try_command=AsyncMock(), device=SimpleNamespace(send_command=None))
        if refusal:
            with pytest.raises(refusal):
                await DreameVacuum.async_send_command(entity, "set_properties", [])
            entity._try_command.assert_not_called()
        else:
            await DreameVacuum.async_send_command(entity, "set_properties", [])
            entity._try_command.assert_awaited_once()
