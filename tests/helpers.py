"""Outils communs aux tests."""

import json
import sys
import threading
from concurrent.futures import Future
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_open_watchers: list = []
_installed: list = []


def _on_audit(event, args):
    if event == "open" and _open_watchers:
        for watch in _open_watchers:
            watch(str(args[0]))


@contextmanager
def files_opened():
    """Fichiers ouverts pendant le bloc : `loop`, par le thread de la boucle d'événements (ce
    qui bloque Home Assistant), et `workers`, par les autres. Vu par Python lui-même : les
    lectures faites par du code C comptent aussi (`zoneinfo`), ce que HA ne détecte pas.
    Sources « .py » ignorées : les tests tournent en mode débogage d'asyncio, qui les relit pour
    noter où chaque tâche a été créée."""
    if _on_audit not in _installed:
        sys.addaudithook(_on_audit)  # un crochet ne se retire pas : un seul, inactif hors du bloc
        _installed.append(_on_audit)
    main, opened = threading.get_ident(), SimpleNamespace(loop=[], workers=[])

    def watch(path):
        if not path.endswith(".py"):
            (opened.loop if threading.get_ident() == main else opened.workers).append(path)

    _open_watchers.append(watch)
    try:
        yield opened
    finally:
        _open_watchers.remove(watch)


def serving(module, device, **coordinator):
    """Les commandes du `module` trouvent `device` comme appareil du robot (commandes réservées aux
    administrateurs : `get_coordinator` ; ouvertes à tous : `readable_coordinator`)."""
    name = "readable_coordinator" if hasattr(module, "readable_coordinator") else "get_coordinator"
    return patch.object(module, name, return_value=SimpleNamespace(device=device, **coordinator))


def robot_answers(device, prop, value):
    """Appareil factice dont le robot répond `value` pour `prop` (relevé ou message)."""
    setattr(device.status, prop.name.lower(), value)
    device._answers[prop.value].append(value)


def answer_to_come(accepted):
    """Ce que rend le pilote pour une commande envoyée sans attendre : la réponse du robot, acceptée (True),
    refusée (False), ou pas encore arrivée (None)."""
    from custom_components.dreame_control.dreame.exceptions import CommandFailedException

    answer = Future()
    if accepted:
        answer.set_result({"code": 0})
    elif accepted is False:
        answer.set_exception(CommandFailedException())
    return answer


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


def robot_with_rooms(rooms, *, selected=3, other=None):
    """Coordinateur factice : pièces (id → nom choisi) de la carte enregistrée n° 3, sélectionnée ou
    non (`selected`) ; `other` : pièces d'un second étage (n° 5)."""

    def segments(names):
        return {i: SimpleNamespace(name=n, custom_name=n, type=0, visibility=True) for i, n in names.items()}

    maps = {3: SimpleNamespace(segments=segments(rooms))}
    if other is not None:
        maps[5] = SimpleNamespace(segments=segments(other))
    status = SimpleNamespace(map_data_list=maps, selected_map=SimpleNamespace(map_id=selected) if selected else None)
    return SimpleNamespace(device=SimpleNamespace(status=status), status=status)


def loaded_robot(hass, coordinator, mac="aa:bb:cc:dd:ee:01", object_id="robot", loaded=True):
    """Robot chargé (entrée LOADED, coordinateur rangé) avec son entité aspirateur ; rend l'entrée."""
    from homeassistant.config_entries import ConfigEntryState
    from homeassistant.helpers import entity_registry as er
    from tests.ha_tools import MockConfigEntry

    from custom_components.dreame_control.const import DOMAIN

    entry = MockConfigEntry(domain=DOMAIN, unique_id=mac)
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.LOADED if loaded else ConfigEntryState.SETUP_IN_PROGRESS)
    entry.runtime_data = coordinator
    registry = er.async_get(hass)
    registry.async_get_or_create("vacuum", DOMAIN, f"{mac}_{DOMAIN}", config_entry=entry, suggested_object_id=object_id)
    # Autre entité du même appareil : ignorée.
    registry.async_get_or_create("sensor", DOMAIN, f"{mac}_battery", config_entry=entry, suggested_object_id=f"{object_id}_battery")
    hass.states.async_set(f"vacuum.{object_id}", "docked")
    return entry
