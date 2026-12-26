"""Outils communs aux tests."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def serving(module, device):
    """Les commandes du `module` trouvent `device` comme appareil du robot (get_coordinator)."""
    return patch.object(module, "get_coordinator", return_value=SimpleNamespace(device=device))


def robot_answers(device, prop, value):
    """Appareil factice dont le robot répond `value` pour `prop` (relevé ou message)."""
    setattr(device.status, prop.name.lower(), value)
    device._answers[prop.value].append(value)


def translated(coordinator, language="fr"):
    """`coordinator` factice qui traduit comme le vrai, avec les traductions livrées."""
    from custom_components.dreame_control import const, coordinator as module

    folder = Path(const.__file__).parent / "translations"
    texts = {lang: json.loads((folder / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", language)}
    coordinator.hass = SimpleNamespace(config=SimpleNamespace(language=language))

    def localize(path, default=None):
        with patch.dict(module._locale_cache, texts):
            return module.DreameVacuumDataUpdateCoordinator.localize(coordinator, path, default)

    coordinator.localize = localize
    return coordinator
