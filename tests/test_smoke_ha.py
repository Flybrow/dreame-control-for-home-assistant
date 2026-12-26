"""scripts/smoke_ha.py (contrôle d'un Home Assistant réel) : ce qu'il reconnaît comme nôtre."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts" / "smoke_ha.py"
spec = importlib.util.spec_from_file_location("smoke_ha", SCRIPT)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


@pytest.mark.parametrize(
    ("config", "ours"),
    [
        # Nettoyage complet, « pas deux fois » : aucune condition d'étage.
        ({"id": "dreame_control_1a2b3c", "conditions": [{"alias": "dc:not_today"}]}, True),
        ({"id": "1700000000000", "actions": [{"alias": "dc:clean", "action": "vacuum.start"}]}, True),
        ({"id": "1700000000000", "triggers": [{"trigger": "state", "id": "dc:state:0"}]}, True),
        # Ancien format de HA : clés au singulier, une seule étape sans liste.
        ({"id": "1700000000000", "condition": {"alias": "dc:map"}}, True),
        ({"id": "1700000000000", "alias": "Lumières", "actions": [{"action": "light.turn_on"}]}, False),
        ({}, False),
    ],
)
def test_schedules_of_the_planning_are_recognised(config, ours):
    assert smoke.is_schedule(config) is ours


@pytest.mark.parametrize(
    ("entry", "ours"),
    [
        ({"name": "custom_components.dreame_control.dreame.device", "message": "Get Device Info Failed"}, True),
        ({"name": "homeassistant.components.automation.matin", "message": ["Error while executing"]}, True),
        ({"name": "homeassistant.helpers.entity", "message": "Update of sensor.x (dreame_control) is taking over 10 seconds"}, True),
        # Dreame Vacuum installé à côté : ses messages ne sont pas les nôtres.
        ({"name": "custom_components.dreame_vacuum.dreame.device", "message": "Get Device Info Failed"}, False),
        ({"name": "homeassistant.components.light", "message": "unavailable"}, False),
    ],
)
def test_log_entries_of_dreame_control_are_recognised(entry, ours):
    assert smoke.is_ours(entry, {"homeassistant.components.automation.matin"}) is ours
