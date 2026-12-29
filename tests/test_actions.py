"""Actions de l'intégration, telles que l'éditeur d'automatisations de HA les propose."""

import json
from pathlib import Path

import pytest
import yaml

from custom_components.dreame_control.const import DOMAIN

from .simulated_robot import simulated, started

PACKAGE = Path(__file__).parent.parent / "custom_components" / DOMAIN
# Langues de l'interface.
LANGUAGES = ("en", "fr", "de", "es", "it", "nl")
# Cibles et données ajoutées par HA à toute action.
COMMON = {"entity_id", "device_id", "area_id", "floor_id", "label_id", "metadata"}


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


@pytest.mark.parametrize("language", LANGUAGES)
async def test_every_action_has_a_name_and_a_description(actions, language):
    texts = json.loads((PACKAGE / "translations" / f"{language}.json").read_text(encoding="utf-8"))["services"]
    assert {name: set(text.get("fields", {})) for name, text in texts.items()} == {
        name: set(fields) for name, fields in actions.items()
    }
    for name, action in texts.items():
        for text in (action, *action.get("fields", {}).values()):
            assert text["name"].strip() and text["description"].strip(), name
