"""Actions destructrices de l'aspirateur réservées aux administrateurs (control/admin_services.py)."""

import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import Context, ServiceCall
from homeassistant.exceptions import Unauthorized

from custom_components.dreame_control.control.admin_services import ADMIN_SERVICES, admin_only, guarded

VACUUM = Path(__file__).parents[1] / "custom_components" / "dreame_control" / "vacuum.py"


def _registrations() -> dict[str, str]:
    """Actions enregistrées dans vacuum.py (généré) → premier argument de `guarded`."""
    text = VACUUM.read_text(encoding="utf-8")
    calls = re.findall(r'platform\.async_register_entity_service\(\s*"(\w+)",.*?guarded\("(\w+)", DreameVacuum\.\w+\.__name__\)', text, re.S)
    assert len(calls) == text.count("platform.async_register_entity_service("), "chaque action passe par guarded()"
    return dict(calls)


def test_every_action_goes_through_guarded_with_its_own_name():
    for service, name in _registrations().items():
        assert service == name


def test_admin_list_names_real_actions_and_keeps_everyday_ones_open():
    registered = set(_registrations())
    assert ADMIN_SERVICES <= registered, ADMIN_SERVICES - registered
    for everyday in ("vacuum_clean_segment", "vacuum_clean_zone", "vacuum_clean_spot", "vacuum_goto", "vacuum_select_map", "vacuum_set_obstacle_ignore"):
        assert everyday not in ADMIN_SERVICES
    for destructive in ("vacuum_delete_map", "vacuum_restore_map", "vacuum_merge_segments", "vacuum_set_restricted_zone", "vacuum_set_property", "vacuum_call_action", "vacuum_rename_segment", "vacuum_set_segment_type"):
        assert destructive in ADMIN_SERVICES


async def test_the_map_to_delete_is_never_guessed(hass):
    # Annoncé facultatif, son absence donnait « int() argument must be… » (TypeError).
    import voluptuous as vol
    import yaml
    from homeassistant.helpers import entity_platform

    from custom_components.dreame_control import vacuum

    schemas = {}
    platform = SimpleNamespace(async_register_entity_service=lambda name, schema, *_, **__: schemas.update({name: schema}))
    hass.data["dreame_control"] = {"entry": SimpleNamespace()}
    token = entity_platform.current_platform.set(platform)
    try:
        with patch.object(vacuum.DreameVacuum, "__init__", lambda *_: None):
            await vacuum.async_setup_entry(hass, SimpleNamespace(entry_id="entry"), lambda *_: None)
    finally:
        entity_platform.current_platform.reset(token)
    schema = vol.Schema(schemas["vacuum_delete_map"])
    assert schema({"map_id": 3}) == {"map_id": 3}
    with pytest.raises(vol.Invalid):
        schema({})
    described = yaml.safe_load((VACUUM.parent / "services.yaml").read_text(encoding="utf-8"))
    assert described["vacuum_delete_map"]["fields"]["map_id"]["required"] is True


def test_guarded_keeps_open_actions_as_method_names():
    assert guarded("vacuum_clean_segment", "async_clean_segment") == "async_clean_segment"
    assert callable(guarded("vacuum_delete_map", "async_delete_map"))


def _call(user_id=None):
    return ServiceCall(
        SimpleNamespace(),
        "dreame_control",
        "vacuum_delete_map",
        {"entity_id": ["vacuum.robot"], "map_id": 3},
        context=Context(user_id=user_id),
    )


async def _member(hass):
    """Utilisateur ordinaire du foyer : non administrateur, mais peut commander les entités.
    (Le premier utilisateur créé devient propriétaire, donc administrateur : il en faut un avant.)"""
    if not await hass.auth.async_get_users():
        await hass.auth.async_create_user("Propriétaire")
    member = await hass.auth.async_create_user("Membre", group_ids=["system-users"])
    assert not member.is_admin
    return member


async def test_non_admin_user_is_refused(hass):
    member = await _member(hass)
    entity = SimpleNamespace(hass=hass, async_delete_map=AsyncMock())
    with pytest.raises(Unauthorized):
        await admin_only("async_delete_map")(entity, _call(member.id))
    entity.async_delete_map.assert_not_called()


async def test_admin_user_and_automations_are_allowed(hass, hass_admin_user):
    for user_id in (hass_admin_user.id, None):
        entity = SimpleNamespace(hass=hass, async_delete_map=AsyncMock())
        await admin_only("async_delete_map")(entity, _call(user_id))
        # Champs de ciblage retirés, comme pour une action enregistrée par son nom de méthode.
        entity.async_delete_map.assert_awaited_once_with(map_id=3)


async def test_through_home_assistant_entity_service(hass, hass_admin_user):
    """Comme dans vacuum.py : action d'entité enregistrée avec guarded(), appelée par HA."""
    import voluptuous as vol
    from homeassistant.helpers import config_validation as cv
    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.service import async_register_entity_service

    member = await _member(hass)
    calls = []

    class Robot(Entity):
        entity_id = "vacuum.robot"

        async def async_delete_map(self, map_id=None):
            calls.append(map_id)

        async def async_clean_segment(self, segments=None):
            calls.append(segments)

    robot = Robot()
    robot.hass = hass
    for service, method in (("vacuum_delete_map", "async_delete_map"), ("vacuum_clean_segment", "async_clean_segment")):
        async_register_entity_service(
            hass,
            "dreame_control",
            service,
            entities={"vacuum.robot": robot},
            func=guarded(service, method),
            job_type=None,
            schema=cv.make_entity_service_schema({vol.Optional("map_id"): int, vol.Optional("segments"): [int]}),
        )
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            "dreame_control", "vacuum_delete_map", {"entity_id": "vacuum.robot", "map_id": 3}, blocking=True, context=Context(user_id=member.id)
        )
    assert calls == []
    # Action de tous les jours : permise à l'utilisateur non administrateur.
    await hass.services.async_call(
        "dreame_control", "vacuum_clean_segment", {"entity_id": "vacuum.robot", "segments": [1]}, blocking=True, context=Context(user_id=member.id)
    )
    await hass.services.async_call(
        "dreame_control", "vacuum_delete_map", {"entity_id": "vacuum.robot", "map_id": 3}, blocking=True, context=Context(user_id=hass_admin_user.id)
    )
    assert calls == [[1], 3]


def test_restricted_methods_are_coroutines():
    """Le wrapper appelle la méthode dans la boucle : une méthode amont devenue synchrone y
    bloquerait (HA l'aurait passée à l'exécuteur). Échec explicite si l'amont change."""
    import inspect

    from custom_components.dreame_control.vacuum import DreameVacuum

    text = VACUUM.read_text(encoding="utf-8")
    for service, method in re.findall(r'guarded\("(\w+)", DreameVacuum\.(\w+)\.__name__\)', text):
        if service in ADMIN_SERVICES:
            assert inspect.iscoroutinefunction(getattr(DreameVacuum, method)), method


async def test_raw_send_command_needs_an_admin(hass, hass_admin_user):
    """vacuum.send_command envoie une commande brute (comme vacuum_set_property) : mêmes droits."""
    from custom_components.dreame_control.vacuum import DreameVacuum

    member = await _member(hass)
    for user_id, allowed in ((member.id, False), (hass_admin_user.id, True), (None, True)):
        entity = SimpleNamespace(hass=hass, _context=Context(user_id=user_id), _try_command=AsyncMock(), device=SimpleNamespace(send_command=None))
        if allowed:
            await DreameVacuum.async_send_command(entity, "set_properties", [])
            entity._try_command.assert_awaited_once()
        else:
            with pytest.raises(Unauthorized):
                await DreameVacuum.async_send_command(entity, "set_properties", [])
            entity._try_command.assert_not_called()


async def test_unknown_user_is_refused(hass):
    """Utilisateur introuvable (supprimé, jeton d'un autre système) : refus, action non lancée."""
    from homeassistant.exceptions import UnknownUser

    entity = SimpleNamespace(hass=hass, async_delete_map=AsyncMock())
    with pytest.raises(UnknownUser):
        await admin_only("async_delete_map")(entity, _call("0123456789abcdef0123456789abcdef"))
    entity.async_delete_map.assert_not_called()


# Actions laissées à tous (nettoyer, déplacer le robot, réglages de nettoyage). Liste explicite :
# une action ajoutée par l'amont doit être classée ici ou dans ADMIN_SERVICES avant d'être publiée.
EVERYDAY_SERVICES = frozenset(
    {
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
        "vacuum_set_obstacle_ignore",
        "vacuum_start_shortcut",
    }
)


def test_every_action_is_classified():
    """Une action sortie de ADMIN_SERVICES, ou nouvelle en amont, serait sinon ouverte à tous sans alerte."""
    registered = set(_registrations())
    assert not ADMIN_SERVICES & EVERYDAY_SERVICES
    assert registered == ADMIN_SERVICES | EVERYDAY_SERVICES, sorted(registered ^ (ADMIN_SERVICES | EVERYDAY_SERVICES))
