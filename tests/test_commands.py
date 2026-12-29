"""Commandes des entités du pilote : un échec est une erreur de l'action, et rien d'autre."""

import logging
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.dreame_control.dreame.exceptions import CommandFailedException

from .simulated_robot import simulated, started


@pytest.mark.parametrize("available", [True, False], ids=["relevés à jour", "derniers relevés en échec"])
async def test_setting_that_fails_is_an_error(hass, available):
    """Robot qui ne répond pas à un réglage. Quand ses derniers relevés avaient échoué aussi, l'action
    réussissait sans rien changer."""
    with simulated(hass) as robots:
        entry = await started(hass)
        robots[0].available = available
        with (
            patch.object(robots[0]._protocol, "set_property", side_effect=TimeoutError),
            pytest.raises(HomeAssistantError),
        ):
            await hass.services.async_call(
                "number", "set_value", {"entity_id": "number.robot_volume", "value": 30}, blocking=True
            )
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_refused_command_is_said_once(hass, caplog):
    """L'erreur est celle de l'action, que HA montre ou écrit : pas une ligne de plus dans le journal."""
    with simulated(hass) as robots:
        entry = await started(hass)
        with patch.object(robots[0], "locate", side_effect=CommandFailedException()), pytest.raises(HomeAssistantError):
            await hass.services.async_call("vacuum", "locate", {"entity_id": "vacuum.robot"}, blocking=True)
        assert not [r for r in caplog.records if r.name.startswith("custom_components.") and r.levelno >= logging.ERROR]
        assert await hass.config_entries.async_unload(entry.entry_id)
