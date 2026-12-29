"""Heures montrées par l'intégration : celles de Home Assistant.

Installé en conteneur sans variable TZ, HA tourne à l'heure UTC et garde le fuseau de l'utilisateur dans ses
réglages : le pilote lisait l'heure du conteneur (historique, sauvegardes de carte, « Ne pas déranger »)."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from PIL.ImageDraw import ImageDraw

from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.map import DreameVacuumMapRenderer
from custom_components.dreame_control.dreame.types import DreameVacuumProperty as P, RecoveryMapInfo

from .map_robot import floor
from .simulated_robot import simulated, started

# 28 décembre 2025, 5 h 33 min 20 s UTC : dernier nettoyage du robot simulé ; 16 h 33 à Nouméa.
LAST = 1766900000


@pytest.fixture
async def noumea(hass):
    """Fuseau qui n'est ni celui du CI (UTC), ni celui d'un poste de développement."""
    await hass.config.async_set_time_zone("Pacific/Noumea")


@pytest.mark.usefixtures("noumea")
async def test_history_and_backups_are_listed_at_the_time_of_home_assistant(hass):
    with simulated(hass) as robots:
        entry = await started(hass)
        status = robots[0].status
        status._cruising_history = status._cleaning_history[:1]
        saved = next(iter(status.map_data_list.values()))
        saved.recovery_map_list = [RecoveryMapInfo(saved.map_id, LAST, None, None, "o", 1)]
        robots[0].data[P.RELOCATION_STATUS.value] = 0  # position connue
        robots[0]._map_manager._map_data.last_updated = LAST
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert "12-28 16:33" in next(iter(status.cleaning_history))
        assert "12-28 16:33" in next(iter(status.cruising_history))
        camera = hass.states.get("camera.robot_map").attributes
        (of_the_map, *_others) = status.attributes["maps"]
        assert [date.utcoffset() for date in (camera["updated_at"], of_the_map["date"])] == [timedelta(hours=11)] * 2
        assert "16:33:20" in of_the_map["recovery_map"][0]
        assert saved.recovery_map_list[0].as_dict()["date"] == "2025-12-28 16:33"
        pictures = hass.data["camera"].get_entity("camera.robot_map").extra_state_attributes
        assert "16:33" in next(iter(pictures["cleaning_history_picture"]))
        assert "16:33" in next(iter(pictures["cruising_history_picture"]))
        assert "16:33:20" in next(iter(pictures["recovery_map_picture"]))
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.usefixtures("noumea")
def test_picture_of_a_past_cleaning_shows_the_time_of_home_assistant():
    written = []
    data = floor(3)
    data.last_updated = LAST
    with patch.object(ImageDraw, "text", lambda _self, _at, text, *_, **__: written.append(text)):
        DreameVacuumMapRenderer().render_map(data, 0, 0, True)
    assert [text for text in written if text.startswith("2025.12.28 ")] == ["2025.12.28 16:33:20"]


@pytest.mark.usefixtures("noumea")
def test_do_not_disturb_follows_the_clock_of_home_assistant(freezer):
    """De 22 h à 8 h : à 23 h chez l'utilisateur, il reste neuf heures, quelle que soit l'heure du conteneur."""
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device.capability.dnd, device.capability.dnd_task = True, False
    device.data |= {P.DND.value: 1, P.DND_START.value: "22:00", P.DND_END.value: "08:00"}
    for time, left in (("2026-01-10 12:00:00+00:00", 9 * 3600), ("2026-01-10 22:00:00+00:00", 0)):
        freezer.move_to(time)
        assert device.status.dnd_remaining == left, time
