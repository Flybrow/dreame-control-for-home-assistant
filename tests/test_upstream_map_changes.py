"""Changement de carte refusé par le robot : la carte affichée reste celle où il est vraiment."""

from types import SimpleNamespace

import pytest

from custom_components.dreame_control.control import editor_api, maps_api
from custom_components.dreame_control.control.devices import selected_floor
from custom_components.dreame_control.dreame.exceptions import CommandFailedException, InvalidActionException, MapSelectFailedException
from custom_components.dreame_control.dreame.types import DreameVacuumProperty as P

from .helpers import serving
from .map_robot import NEW_ID, MapRobot, floor

GROUND, UPSTAIRS = 5, 3


@pytest.fixture(params=[True, False], ids=["compte Dreame", "compte Xiaomi"])
def robot(request, monkeypatch):
    """Deux étages, robot au rez-de-chaussée."""
    return MapRobot(monkeypatch, [floor(GROUND), floor(UPSTAIRS)], GROUND, dreame_cloud=request.param)


def test_accepted_floor_change_is_displayed_at_once(robot):
    assert robot.device.set_selected_map(UPSTAIRS)
    assert (robot.current, robot.displayed, selected_floor(robot.device)) == (UPSTAIRS, UPSTAIRS, UPSTAIRS)


def test_accepted_floor_change_is_not_an_error_before_the_first_live_map(robot):
    # Démarrage de HA : cartes enregistrées lues, carte en direct pas encore reçue. L'étage changeait,
    # mais l'interface annonçait un échec.
    robot.maps._map_data = None
    robot.maps._need_map_list_request = False
    assert robot.device.set_selected_map(UPSTAIRS)
    assert robot.current == UPSTAIRS
    assert robot.maps._need_map_list_request  # relue sans attendre
    robot.shows(UPSTAIRS)
    assert (robot.displayed, selected_floor(robot.device)) == (UPSTAIRS, UPSTAIRS)


def test_refused_floor_change_keeps_the_floor_displayed(robot):
    robot.refuses.add("sm")
    with pytest.raises(MapSelectFailedException):
        robot.device.set_selected_map(UPSTAIRS)
    assert (robot.displayed, selected_floor(robot.device)) == (GROUND, GROUND)
    robot.read_maps()
    assert (robot.current, robot.displayed, selected_floor(robot.device)) == (GROUND, GROUND, GROUND)


def test_refused_deletion_keeps_the_map(robot):
    robot.refuses.add("cm")
    with pytest.raises(CommandFailedException):
        robot.device.delete_map(GROUND)
    assert set(robot.device.status.map_data_list) == {GROUND, UPSTAIRS}
    assert robot.displayed == GROUND


def test_accepted_deletion_of_the_displayed_floor(robot):
    assert robot.device.delete_map(GROUND)
    assert list(robot.device.status.map_data_list) == [UPSTAIRS]
    assert robot.displayed == UPSTAIRS
    assert robot.orders == [{"cm": {}, "mapid": GROUND}]


def test_accepted_deletion_without_multi_floor_forgets_every_map(robot):
    # Plusieurs étages désactivés : le robot efface toutes ses cartes avec celle qu'il utilise.
    robot.device.data[P.MULTI_FLOOR_MAP.value] = 0
    assert robot.device.delete_map(GROUND)
    assert not robot.device.status.map_data_list
    assert robot.orders == [{"cm": {}, "mapid": GROUND}]


@pytest.mark.parametrize("decision", ["save_temporary_map", "discard_temporary_map", "replace_temporary_map"])
def test_refused_decision_on_a_new_map_can_be_taken_again(robot, decision):
    robot.shows(NEW_ID)
    robot.refuses.add("cw")
    with pytest.raises(CommandFailedException):
        getattr(robot.device, decision)()
    assert robot.device.status.has_temporary_map
    robot.refuses.clear()
    assert getattr(robot.device, decision)()
    assert not robot.device.status.has_temporary_map
    assert len(robot.orders) == 2


@pytest.mark.parametrize("address", [None, "https://files.example/user/backup.mb?Signature=abc"])
def test_backup_that_cannot_be_downloaded_does_not_reveal_its_file(robot, address):
    # Avant : l'adresse signée du plan (lisible sans compte) allait dans le journal et l'interface, puis le nom
    # du fichier, qui porte les identifiants du compte et du robot.
    robot.device.data[P.MAP_RECOVERY_STATUS.value] = 0
    robot.device.status.map_data_list[GROUND].recovery_map_list = [SimpleNamespace(object_name="user/backup.mb")]
    robot.device.recovery_map_file = lambda *_: (None, address, "user/backup.mb")
    with pytest.raises(InvalidActionException) as refusal:
        robot.device.restore_map(1, GROUND)
    assert refusal.value.translation_key == "map_recovery_failed"
    assert refusal.value.translation_placeholders["error"] == ("download failed" if address else "file not found")
    assert "backup.mb" not in str(refusal.value)


async def _calls(hass, hass_ws_client, robot):
    """Commandes de l'interface, avec ce robot : (étape du choix d'étage, enregistrement des zones)."""
    maps_api.register(hass)
    editor_api.register(hass)
    client = await hass_ws_client(hass)

    async def call(**message):
        with serving(maps_api, robot.device), serving(editor_api, robot.device):
            await client.send_json_auto_id({"entry_id": "e", **message})
            answer = await client.receive_json()
        return "ok" if answer["success"] else answer["error"]["code"]

    async def select(map_id):
        return await call(type="dreame_control/maps/action", op="select", map_id=map_id)

    async def save_zone(map_id):
        return await call(type="dreame_control/restrictions/save", map_id=map_id, walls=[], zones=[[10, 10, 50, 50]], no_mops=[])

    return select, save_zone


async def test_zones_stay_on_the_floor_they_were_drawn_on(hass, hass_ws_client, robot):
    select, save_zone = await _calls(hass, hass_ws_client, robot)
    robot.refuses.add("sm")
    assert await select(UPSTAIRS) == "refused"
    robot.read_maps()
    # L'interface affiche toujours le rez-de-chaussée : des zones de l'autre étage sont refusées.
    assert await save_zone(UPSTAIRS) == "other_map"
    assert await save_zone(GROUND) == "ok"
    assert (robot.zones(GROUND), robot.zones(UPSTAIRS)) == ([(10, 10, 50, 50)], [])


async def test_nothing_is_written_while_the_floor_is_uncertain(hass, hass_ws_client, robot):
    select, save_zone = await _calls(hass, hass_ws_client, robot)
    robot.loses_answer_to.add("sm")  # le robot change d'étage, mais sa réponse se perd
    assert await select(UPSTAIRS) == "refused"
    robot.read_maps()
    assert (robot.current, robot.displayed) == (UPSTAIRS, GROUND)
    assert await save_zone(GROUND) == "other_map"
    assert (robot.zones(GROUND), robot.zones(UPSTAIRS)) == ([], [])
    robot.shows(UPSTAIRS)  # sa carte arrive
    assert await save_zone(UPSTAIRS) == "ok"
    assert robot.zones(UPSTAIRS) == [(10, 10, 50, 50)]
