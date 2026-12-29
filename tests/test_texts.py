"""Textes de l'intégration affichés par Home Assistant : ceux que les entités demandent existent, et rien
n'est livré sans usage."""

import json
import re
from importlib import import_module
from itertools import chain
from pathlib import Path

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations, async_translate_state_attr

from custom_components.dreame_control.const import DOMAIN
from tests.simulated_robot import simulated, started

PACKAGE = Path(__file__).resolve().parent.parent / "custom_components" / "dreame_control"


async def test_vacuum_attributes_are_translated(hass):
    """Aspiration et statut de l'aspirateur : leurs textes portaient encore le nom de l'intégration
    d'origine, et Home Assistant affichait « turbo » ou « sleeping »."""
    hass.config.language = "fr"
    with simulated(hass):
        await started(hass)
        await async_get_translations(hass, "fr", "entity", [DOMAIN])
        state = hass.states.get("vacuum.robot")
        entry = er.async_get(hass).async_get("vacuum.robot")
        device_class = state.attributes.get("device_class")
        for attribute, value, text in (
            ("fan_speed", state.attributes["fan_speed"], "Classique"),
            ("fan_speed", "silent", "Silencieux"),
            ("status", "sleeping", "En veille"),
        ):
            shown = async_translate_state_attr(
                hass, value, "vacuum", entry.platform, entry.translation_key, device_class, attribute
            )
            assert shown == text


def test_every_entity_has_its_name():
    """Nom de chaque entité du pilote : sans texte à sa clé, elle garde un nom en anglais, sans erreur."""
    texts = json.loads((PACKAGE / "translations" / "en.json").read_text(encoding="utf-8"))["entity"]
    unnamed = {}
    for platform in ("binary_sensor", "button", "camera", "number", "select", "sensor", "switch", "time"):
        module = import_module(f"custom_components.dreame_control.{platform}")
        described = [value for value in vars(module).values() if isinstance(value, tuple) and value and hasattr(value[0], "key")]
        assert described, platform
        sources = [
            (description.key, getattr(description, "property_key", None) or getattr(description, "action_key", None))
            for description in chain.from_iterable(described)
        ]
        keys = {key or source.name.lower() for key, source in sources}
        if missing := keys - {key for key, text in texts[platform].items() if text.get("name")}:
            unnamed[platform] = sorted(missing)
    assert unnamed == {}


def test_no_text_without_a_use():
    """Traductions : ni textes d'écrans de la carte payante rangés parmi ceux des entités (« input »,
    « Edit doors »…), ni messages que rien n'affiche."""
    platforms = {path.stem for path in PACKAGE.glob("*.py")}
    code = "\n".join(path.read_text(encoding="utf-8") for path in PACKAGE.rglob("*.py") if path.name != "resources.py")
    texts = json.loads((PACKAGE / "translations" / "en.json").read_text(encoding="utf-8"))
    assert set(texts["entity"]) <= platforms
    keys = {key for entities in texts["entity"].values() for key in entities}
    keys |= {key.removesuffix("_low") for part in texts["entity_component"].values() for key in part["state"]}
    keys |= {*texts["exceptions"], *texts["options"].get("error", {}), *texts["config"]["error"]}
    assert not sorted(key for key in keys if not re.search(rf"\b{key}\b", code, re.IGNORECASE))
