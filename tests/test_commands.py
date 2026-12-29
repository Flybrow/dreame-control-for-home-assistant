"""Commandes des entités du pilote : un échec est une erreur de l'action, et rien d'autre."""

import logging
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.exceptions import CommandFailedException, NotFoundException
from custom_components.dreame_control.dreame.types import (
    DreameVacuumAction,
    DreameVacuumProperty as P,
    DreameVacuumStatus as S,
    DreameVacuumTaskStatus as T,
)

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


async def _by_name(hass, action, **data):
    await hass.services.async_call(DOMAIN, f"vacuum_{action}", {"entity_id": "vacuum.robot", **data}, blocking=True)


async def test_only_commands_of_the_robot_are_reachable_by_name(hass):
    """Actions « avancées » : elles atteignaient toute méthode du pilote. « disconnect » coupait le robot jusqu'au
    redémarrage, sans un mot."""
    with simulated(hass) as robots:
        entry = await started(hass)
        for name in ("disconnect", "connect_device", "listen", "schedule_update", "data", "_update_status", "inconnu"):
            with pytest.raises(HomeAssistantError) as refused:
                await _by_name(hass, "call_action", key=name)
            assert refused.value.translation_key == "invalid_action", name
        for name in ("property", "properties", "auto_switch_property", "inconnu"):
            with pytest.raises(HomeAssistantError) as refused:
                await _by_name(hass, "set_property", key=name, value=1, params=[1, 2])
            assert refused.value.translation_key == "invalid_value", name
        assert not robots[0].disconnected
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_message_gives_the_name_that_was_asked(hass):
    """Commande impossible : le message citait un numéro interne, ou le nom en capitales."""
    with simulated(hass) as robots:
        entry = await started(hass)
        robots[0].capability.dnd_task = False
        for name in ("battery_level", "cruise_schedule", "dnd_task", "Inconnu"):
            with pytest.raises(HomeAssistantError) as refused:
                await _by_name(hass, "set_property", key=name, value="1")
            assert refused.value.translation_placeholders == {"parameter": "property", "value": name}
        with pytest.raises(HomeAssistantError) as refused:
            await _by_name(hass, "call_action", key="disconnect")
        assert refused.value.translation_placeholders == {"action": "disconnect"}
        for key, how in (
            ("action_call_failed", patch.object(robots[0], "call_action", return_value=None)),
            ("unknown_action", patch.object(robots[0], "action_mapping", {})),
        ):
            with how, pytest.raises(HomeAssistantError) as refused:
                await _by_name(hass, "call_action", key="play_sound")
            assert (refused.value.translation_key, refused.value.translation_placeholders) == (
                key,
                {"action": "play_sound"},
            )
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_commands_of_the_robot_by_name(hass):
    """Méthode ou action du robot, réglage qui a sa propriété ou non : comme avant."""
    with simulated(hass) as robots:
        entry = await started(hass)
        robot = robots[0]
        with (
            patch.object(robot, "start_mapping") as start,
            patch.object(robot, "delete_scheduled_task") as delete,
            patch.object(robot, "call_action", return_value={"code": 0}) as call,
            patch.object(robot, "set_volume") as volume,
            patch.object(robot, "set_map_rotation") as rotation,
            patch.object(robot, "set_segment_order") as order,
        ):
            await _by_name(hass, "call_action", key="start_mapping")
            await _by_name(hass, "call_action", key="delete_scheduled_task", value="3")
            await _by_name(hass, "call_action", key="PLAY_SOUND")
            await _by_name(hass, "set_property", key="volume", value=40)
            await _by_name(hass, "set_property", key="map_rotation", value="90")
            await _by_name(hass, "set_property", key="segment_order", value=1, params=[3, 1])
        start.assert_called_once_with()
        delete.assert_called_once_with("3")
        call.assert_called_once_with(DreameVacuumAction.PLAY_SOUND, None)
        volume.assert_called_once_with(40)
        rotation.assert_called_once_with(90)
        order.assert_called_once_with(3, 1)
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_obstacle_to_ignore_before_the_map_is_there(hass):
    """Carte pas encore reçue : l'action le dit ; elle échouait sur une erreur interne."""
    with simulated(hass) as robots:
        entry = await started(hass)
        robot = robots[0]
        robot.capability.ai_detection = True
        with patch.object(type(robot.status), "current_map", None), pytest.raises(NotFoundException):
            robot.set_obstacle_ignore(100, 100, True)
        assert await hass.config_entries.async_unload(entry.entry_id)


def test_carpets_of_a_robot_without_an_account(monkeypatch):
    """Pas de compte, donc pas de carte : une fois les tapis reçus par le robot, l'amont s'arrêtait sur une
    erreur interne, sans relire l'état."""
    robot = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    robot.capability.carpet_recognition = True
    robot.data[P.STATUS.value], robot.data[P.TASK_STATUS.value] = S.CHARGING.value, T.COMPLETED.value
    sent, read_again = [], []
    monkeypatch.setattr(robot, "schedule_update", lambda *_args: read_again.append(True))
    monkeypatch.setattr(robot._protocol, "action_async", lambda done, *args: (sent.append(args), done({"code": 0})))
    robot.set_carpet_area([[0, 0, 1000, 1000]])
    assert len(sent) == 1 and read_again
