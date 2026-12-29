"""Actions de l'intégration, telles que l'éditeur d'automatisations de HA les propose."""

import json
from pathlib import Path

import pytest
import voluptuous as vol
import yaml
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from custom_components.dreame_control.const import DOMAIN

from .simulated_robot import simulated, started

PACKAGE = Path(__file__).parent.parent / "custom_components" / DOMAIN
# Langues de l'interface.
LANGUAGES = ("en", "fr", "de", "es", "it", "nl")
# Cibles et données ajoutées par HA à toute action.
COMMON = {"entity_id", "device_id", "area_id", "floor_id", "label_id", "exclude", "metadata"}


def _fields(schema):
    """Champs acceptés par une action : nom → (obligatoire, vérification)."""
    found = {}
    parts = [schema]
    while parts:
        part = parts.pop()
        if isinstance(part, dict):
            found |= {str(key): (type(key).__name__ == "Required", check) for key, check in part.items()}
        else:
            parts += getattr(part, "validators", None) or ([part.schema] if hasattr(part, "schema") else [])
    return {name: field for name, field in found.items() if name not in COMMON}


@pytest.fixture
async def actions(hass):
    with simulated(hass):
        entry = await started(hass)
        yield {name: _fields(service.schema) for name, service in hass.services.async_services_for_domain(DOMAIN).items()}
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_every_action_is_described(actions):
    """Sans description, l'éditeur montre l'action sous son nom technique, et ses champs en YAML."""
    described = yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8"))
    assert {
        name: {field: bool(details.get("required")) for field, details in (action.get("fields") or {}).items()}
        for name, action in described.items()
    } == {name: {field: required for field, (required, _check) in fields.items()} for name, fields in actions.items()}
    for name, action in described.items():
        assert action["target"]["entity"]["integration"] == DOMAIN, name
        for field, details in (action.get("fields") or {}).items():
            # Chaque choix de la liste est accepté par l'action.
            for option in (details["selector"].get("select") or {}).get("options", []):
                actions[name][field][1](option)


async def test_values_given_by_room(actions):
    """Pièces données par numéro : écrit sans guillemets dans une automatisation, il est compris. Une valeur mal
    formée donnait une erreur technique (TypeError), parfois une fois la première pièce déjà changée."""
    wall = [0, 0, 600, 600.5, 0, 0, 500, 500, 0, 0.7071, -0.7071]  # En biais
    for action, field, right, wrong in (
        ("vacuum_set_segment_type", "type", [[2, 0, ""], [4, 0, None], [0, 0, "Atelier"]], [3, [2], [2, 0], ["x", 0, ""]]),
        ("vacuum_set_floor_material", "material", [[2, 0], [1, 90], [2, None]], [3, [2], ["x", 0], "20"]),
        ("vacuum_set_walls", "walls", [[wall], [wall, [*wall[:8], None, None, None]], []], [wall, 3, [wall[1:]], [["x", *wall[1:]]]]),
        ("vacuum_set_mop_type", "mop_type", ["A", "B", "C"], ["mop_a", "", None, 1]),
    ):
        check = vol.Schema(actions[action][field][1])
        for value in right:
            assert check({1: value, "2": value}) == {"1": value, "2": value}, action
        for value in (*({1: value} for value in wrong), {"salon": right[0]}, [1], "1", 1):
            with pytest.raises(vol.Invalid):
                check(value)


async def test_actions_are_known_while_the_robot_is_off(hass):
    """Robot injoignable au démarrage de HA. Inscrites avec lui, ses actions n'existaient pas : HA signalait
    comme fausse une automatisation correcte, et demandait d'en retirer l'action."""
    described = yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8"))
    with simulated(hass, reachable=False):
        entry = await started(hass)
        assert entry.state is ConfigEntryState.SETUP_RETRY
        assert set(hass.services.async_services_for_domain(DOMAIN)) == set(described)
        action = {"action": f"{DOMAIN}.vacuum_clean_segment", "target": {"entity_id": "vacuum.robot"}, "data": {"segments": [1]}}
        automation = {"id": "a", "alias": "Ménage", "triggers": [{"trigger": "event", "event_type": "go"}], "actions": [action]}
        assert await async_setup_component(hass, "automation", {"automation": automation})
        await hass.async_block_till_done()
        hass.bus.async_fire("go")
        await hass.async_block_till_done()
    assert hass.states.get("automation.menage").attributes["last_triggered"]
    assert [issue.issue_id for issue in ir.async_get(hass).issues.values() if issue.domain == "automation"] == []


@pytest.mark.parametrize("language", LANGUAGES)
async def test_every_action_has_a_name_and_a_description(actions, language):
    texts = json.loads((PACKAGE / "translations" / f"{language}.json").read_text(encoding="utf-8"))["services"]
    assert {name: set(text.get("fields", {})) for name, text in texts.items()} == {
        name: set(fields) for name, fields in actions.items()
    }
    for name, action in texts.items():
        for text in (action, *action.get("fields", {}).values()):
            assert text["name"].strip() and text["description"].strip(), name
