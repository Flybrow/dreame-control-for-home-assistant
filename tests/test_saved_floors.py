"""Étages enregistrés : un étage que le cloud n'a pas donné n'est pas un étage supprimé."""

import json
import time
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from custom_components.dreame_control import coordinator as coordinator_module
from custom_components.dreame_control.control import devices
from custom_components.dreame_control.dreame.map import DreameVacuumMapDecoder
from custom_components.dreame_control.dreame.types import DreameVacuumProperty as P, MapFrameType

from .simulated_robot import floor, simulated, started
from .test_clean_area import AREAS, _associated, _clean, _said_to_have_changed, _seen


@contextmanager
def cloud(maps, listed=(1, 2), *, during=None, robot_on=None):
    """Compte qui range chaque étage dans son fichier. Rend `failing` (étage, ou « liste » : ce que donne son
    téléchargement) et le nombre de lectures de la liste. `during` : appelé pendant un téléchargement.
    `robot_on` : étage du robot, dont la carte en direct arrive à chaque demande."""
    failing, reads = {}, []

    def download(name="", _timestamp=None):
        if name == "liste":
            reads.append(name)
            listing = {"mapstr": [{"rismobj": str(i)} for i in listed], "server": 1, "curr_id": robot_on or 1}
            return failing.get(name, json.dumps(listing).encode())
        if during:
            during()
        failure = failing.get(int(name), name.encode())
        if isinstance(failure, Exception):
            raise failure
        return failure

    def decode(raw, *_args):
        if raw == "illisible":
            return None
        if raw == "abîmé":
            raise ValueError("carte abîmée")
        data = floor(int(raw), 3)
        data.map_index = None  # donné ensuite, selon la liste
        return data

    def live(*_args):
        if robot_on is None:
            return False
        shown, saved = floor(robot_on, 3, saved=False), floor(robot_on, 3)
        shown.map_index = saved.map_index = None
        maps._latest_map_id = shown.map_id
        frame = SimpleNamespace(
            timestamp_ms=shown.timestamp_ms, map_id=shown.map_id, frame_id=1, frame_type=MapFrameType.I.value
        )
        with patch.object(DreameVacuumMapDecoder, "decode_map_data_from_partial", return_value=(shown, saved)):
            return maps._add_map_data(frame)

    maps._map_list_object_name = "liste"
    with (
        patch.object(maps, "_get_interim_file_data", download),
        patch.object(DreameVacuumMapDecoder, "decode_saved_map", side_effect=decode),
        patch.object(maps, "_request_current_map", live),
        patch.object(maps, "_request_i_map"),
    ):
        yield failing, reads


def _numbers(maps):
    return {i: saved.map_index for i, saved in sorted(maps._saved_map_data.items())}


FAILURES = [None, OSError("connexion coupée"), "illisible".encode(), "abîmé".encode()]


@pytest.mark.parametrize("failure", FAILURES, ids=["aucune réponse", "erreur", "illisible", "abîmé"])
@pytest.mark.parametrize("known", [(1, 2), (1,)], ids=["étages connus", "étage 1 seul connu"])
async def test_missing_floor_is_not_a_deleted_one(hass, failure, known):
    """L'amont oubliait l'étage, et HA demandait d'associer de nouveau les pièces à celles de la maison."""
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        maps._saved_map_data = {i: maps._saved_map_data[i] for i in known}
        maps._map_list = list(known)
        with cloud(maps) as (failing, reads):
            failing[2] = failure
            maps.update()
            assert list(maps._saved_map_data) == list(known)
            assert not maps.saved_maps_read and not _said_to_have_changed(hass, coordinator)
            # Relue aux relevés suivants, sans s'acharner.
            for _ in range(6):
                maps.update()
            assert len(reads) == 4
            assert not maps.saved_maps_read and not _said_to_have_changed(hass, coordinator)
            # Le robot annonce une nouvelle liste : le compteur repart.
            maps.request_next_map_list()
            for _ in range(6):
                maps.update()
            assert len(reads) == 8 and not maps.saved_maps_read
            failing.clear()
            maps.request_next_map_list()
            maps.update()
            maps.update()
            assert len(reads) == 9 and maps.saved_maps_read and list(maps._saved_map_data) == [1, 2]
            assert not _said_to_have_changed(hass, coordinator)


async def test_floor_read_again_after_a_failure(hass):
    async with _associated(hass) as (_coordinator, robot):
        maps = robot._map_manager
        maps._saved_map_data, maps._map_list = {1: maps._saved_map_data[1]}, [1]
        with cloud(maps) as (failing, reads):
            failing[2] = None
            maps.update()
            failing.clear()
            maps.update()
            maps.update()
        assert len(reads) == 2 and maps.saved_maps_read and list(maps._saved_map_data) == [1, 2]


async def test_unreadable_list_is_read_again(hass):
    """Étage ajouté dans l'appli : la nouvelle liste, abîmée en route, est redemandée au relevé suivant."""
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        with cloud(maps, listed=(1,)):
            maps.update()
        assert _numbers(maps) == {1: 1} and coordinator.maps_read
        with cloud(maps) as (failing, reads):
            failing["liste"] = b"{"
            maps.request_next_map_list()
            maps.update()
            assert _numbers(maps) == {1: 1} and not coordinator.maps_read
            failing.clear()
            maps.update()
            assert len(reads) == 2 and _numbers(maps) == {1: 1, 2: 2} and coordinator.maps_read


async def test_robot_without_an_account_has_no_map(hass, caplog):
    """Compte retiré, robot commandé en local : pas de carte, donc rien à comparer."""
    async with _associated(hass) as (coordinator, robot):
        maps, robot._map_manager = robot._map_manager, None
        assert not _said_to_have_changed(hass, coordinator)
        assert "Unexpected error" not in caplog.text
        robot._map_manager = maps


async def _cleaned(hass, robot, area):
    """Pièces nettoyées par `vacuum.clean_area`, ou la raison de son refus."""
    with patch.object(robot, "clean_segment") as clean:
        try:
            await _clean(hass, area)
        except ServiceValidationError as refusal:
            assert not clean.called
            return refusal.translation_key
        return clean.call_args.args[0]


MISSING = [(2, 1, 1), (2, 1, 2), (2, 2, 1), (2, 2, 2), (3, 1, 1), (3, 2, 3), (3, 3, 2), (3, 3, 3)]


@pytest.mark.parametrize(("floors", "robot_on", "missing"), MISSING)
@pytest.mark.parametrize("failure", [None, "abîmé".encode()], ids=["aucune réponse", "abîmé"])
async def test_robot_knows_its_floor_while_one_is_missing(hass, floors, robot_on, missing, failure):
    """Démarrage, un étage illisible. Celui du robot arrive avec la carte en direct : il est connu tout de suite, même
    si c'est lui qui manque (un autre passait pour le sien : zones et programmations du mauvais étage)."""
    async with _associated(hass) as (_coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        with cloud(maps, listed=range(1, floors + 1), robot_on=robot_on) as (failing, reads):
            failing[missing] = failure
            for _ in range(6):
                maps.update()
                assert devices.selected_floor(robot) == robot_on
                assert not devices.floor_changing(robot)
                assert sorted(maps._saved_map_data) == sorted({robot_on, *range(1, floors + 1)} - ({missing} - {robot_on}))
            assert len(reads) == 4
            failing.clear()
            maps.request_next_map_list()
            maps.update()
            maps.update()
            assert _numbers(maps) == {i: i for i in range(1, floors + 1)} and maps.saved_maps_read


@pytest.mark.parametrize(("floors", "robot_on", "missing"), MISSING)
@pytest.mark.parametrize("associated", [(1,), (1, 2)], ids=["étage 1 associé", "deux étages associés"])
async def test_no_room_of_another_floor_is_cleaned(hass, floors, robot_on, missing, associated):
    """Les étages sont numérotés dans l'ordre, et HA note les pièces avec ce numéro : quand un étage manque, « nettoie
    la cuisine » du premier nettoyait une pièce de celui du robot. L'association peut être plus ancienne qu'un étage."""
    async with _associated(hass) as (_coordinator, robot):
        er.async_get(hass).async_update_entity_options(
            "vacuum.robot", "vacuum", {"area_mapping": AREAS, "last_seen_segments": _seen(*associated)}
        )
        maps = robot._map_manager
        maps._init_data()
        right = {area: [1] if robot_on == number else "rooms_other_floor" for area, number in (("cuisine", 1), ("chambre", 2))}
        with cloud(maps, listed=range(1, floors + 1), robot_on=robot_on) as (failing, _reads):
            failing[missing] = None
            for _ in range(6):
                maps.update()
                for area, expected in right.items():
                    # Tous connus si celui qui manque est celui du robot.
                    assert await _cleaned(hass, robot, area) == (expected if missing == robot_on else "rooms_floor_unknown")
            failing.clear()
            maps.request_next_map_list()
            maps.update()
            maps.update()
            for area, expected in right.items():
                assert await _cleaned(hass, robot, area) == expected


@pytest.mark.parametrize("unreadable", ["liste", 1], ids=["liste", "seul étage"])
async def test_only_floor_comes_with_the_live_map(hass, unreadable):
    async with _associated(hass, floors=1) as (_coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        with cloud(maps, listed=(1,), robot_on=1) as (failing, _reads):
            failing[unreadable] = None
            for _ in range(6):
                maps.update()
                assert _numbers(maps) == {1: 1}
                assert await _cleaned(hass, robot, "cuisine") == [1]


async def test_deleted_floor_does_not_come_back_with_the_live_map(hass):
    """Étage supprimé dans l'appli, que le robot montre encore : la liste, lue en entier, ne l'a plus."""
    async with _associated(hass) as (_coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        with cloud(maps, robot_on=3):
            for _ in range(3):
                maps.update()
        assert _numbers(maps) == {1: 1, 2: 2}


async def test_rooms_are_cleaned_right_after_a_floor_was_deleted(hass):
    """Étage supprimé depuis l'interface : la liste du robot en compte encore un de plus jusqu'à sa relecture."""
    async with _associated(hass) as (_coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        with cloud(maps, robot_on=1):
            maps.update()
            maps.editor.delete_map(2)
            assert _numbers(maps) == {1: 1}
            assert await _cleaned(hass, robot, "cuisine") == [1]


async def test_list_is_read_again_during_a_cleaning(hass):
    """Compte Xiaomi, HA redémarré pendant un nettoyage : la liste n'était redemandée qu'à la fin."""
    async with _associated(hass) as (_coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        maps._protocol.dreame_cloud, maps._device_running = False, True
        with cloud(maps, robot_on=2) as (failing, reads):
            failing["liste"] = None
            maps.update()
            assert len(reads) == 1 and _numbers(maps) == {2: 1}
            failing.clear()
            maps.update()
            assert len(reads) == 2 and _numbers(maps) == {1: 1, 2: 2}


async def test_missing_floor_is_asked_again_later(hass):
    """Étage illisible plus longtemps que les premières relectures : relu toutes les dix minutes, sans attendre que
    le robot annonce une autre liste. D'ici là, les numéros peuvent être décalés : aucune pièce n'est lancée."""
    async with _associated(hass, floors=3) as (coordinator, robot):
        maps = robot._map_manager
        maps._init_data()

        def later(seconds):
            maps._map_list_time = time.monotonic() - seconds
            maps.update()
            maps.update()

        with cloud(maps, listed=(1, 2, 3), robot_on=3) as (failing, reads):
            failing[2] = None
            for _ in range(8):
                maps.update()
            assert len(reads) == 4 and _numbers(maps) == {1: 1, 3: 2} and not coordinator.maps_read
            assert await _cleaned(hass, robot, "chambre") == "rooms_floor_unknown"
            later(590)
            assert len(reads) == 4
            later(610)
            assert len(reads) == 5 and _numbers(maps) == {1: 1, 3: 2}
            failing.clear()
            later(610)
            assert len(reads) == 6 and _numbers(maps) == {1: 1, 2: 2, 3: 3} and coordinator.maps_read
            assert await _cleaned(hass, robot, "chambre") == "rooms_other_floor"
            later(610)
            assert len(reads) == 6


async def test_no_room_is_cleaned_before_the_list_is_known(hass):
    """Robot qui vient de démarrer : il a une liste d'étages, sans dire encore où. Le sien est montré, seul, avec
    le numéro 1."""
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        maps._init_data()
        robot.data[P.MAP_LIST.value] = ""
        with cloud(maps, robot_on=2):
            maps._map_list_object_name = None
            maps.update()
            assert _numbers(maps) == {2: 1} and not coordinator.maps_read
            assert await _cleaned(hass, robot, "cuisine") == "rooms_floor_unknown"
            maps._map_list_object_name = "liste"
            maps.update()
            assert _numbers(maps) == {1: 1, 2: 2}
            assert await _cleaned(hass, robot, "chambre") == [1]


async def test_only_floor_is_cleaned_without_the_list(hass):
    async with _associated(hass, floors=1) as (coordinator, robot):
        robot.data[P.MAP_LIST.value] = ""
        assert not coordinator.maps_read
        assert await _cleaned(hass, robot, "cuisine") == [1]


async def test_rooms_are_not_compared_during_the_download(hass):
    """Relevé du robot reçu entre deux étages."""
    async with _associated(hass) as (coordinator, robot):
        maps, during = robot._map_manager, []
        maps._saved_map_data, maps._map_list = {1: maps._saved_map_data[1]}, [1]
        with cloud(maps, during=lambda: during.append(_said_to_have_changed(hass, coordinator))):
            maps.update()
        assert during == [False, False] and maps.saved_maps_read
        assert not _said_to_have_changed(hass, coordinator)


async def test_rooms_are_not_compared_before_the_list_is_known(hass):
    """Démarrage : le robot n'a pas encore dit où est sa liste d'étages, seul l'étage courant est là."""
    async with _associated(hass) as (coordinator, robot):
        maps = robot._map_manager
        maps._saved_map_data, maps._map_list = {1: maps._saved_map_data[1]}, [1]
        robot.data[P.MAP_LIST.value] = ""
        assert not _said_to_have_changed(hass, coordinator)
        del robot.data[P.MAP_LIST.value]  # robot qui n'en a pas : l'autre étage n'existe plus
        assert _said_to_have_changed(hass, coordinator)


def _entities(hass, entry):
    registry = er.async_get(hass)
    return {e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}


@pytest.mark.parametrize(
    ("listed", "live", "kept"),
    [(None, True, False), (None, False, True), ("", True, True), ('{"object_name": ""}', True, True)],
    ids=["robot sans liste", "robot sans liste, ni carte", "liste vide", "liste sans fichier"],
)
async def test_floors_are_deleted_only_when_the_list_is_known(hass, listed, live, kept):
    """La carte en direct arrive, avec le seul étage courant. Robot qui n'a pas de liste d'étages : les autres
    n'existent plus. Robot qui n'a pas encore dit où est la sienne (il vient de démarrer), ou dont la carte n'est
    pas encore là : on n'en sait rien."""
    with simulated(hass, floors=2, rooms=3) as robots:
        entry = await started(hass)
        before = _entities(hass, entry)
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        make = coordinator_module.DreameVacuumDevice

        def one_floor(*args, **kwargs):
            device = make(*args, **kwargs)
            maps = device._map_manager
            maps._saved_map_data, maps._map_list = ({1: maps._saved_map_data[1]}, [1]) if live else ({}, [])
            if not live:
                maps._map_data = maps._selected_map_id = None
            if listed is not None:
                device.data[P.MAP_LIST.value] = listed
            return device

        with patch.object(coordinator_module, "DreameVacuumDevice", one_floor):
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
        assert len(robots) == 2 and "camera.robot_map_2" in before
        assert ("camera.robot_map_2" in _entities(hass, entry)) is kept
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


@pytest.mark.parametrize(("model", "version"), [("r2205", 1), ("r2449k", 3)])
async def test_entities_survive_a_start_without_the_cloud(hass, model, version):
    """HA redémarre pendant que le compte est injoignable : les entités des pièces et des étages sortaient du
    registre jusqu'à la lecture suivante, même celles que l'utilisateur avait renommées."""
    with simulated(hass, floors=2, rooms=3, model=model, version=version) as robots:
        entry = await started(hass)
        registry = er.async_get(hass)
        registry.async_update_entity("select.robot_room_1_name", new_entity_id="select.mon_salon", name="Mon salon")
        registry.async_update_entity("camera.robot_map_2", name="Mon étage")
        await hass.async_block_till_done()
        before = _entities(hass, entry)
        kinds = {e.split(".")[0] for e in before if "_room_" in e}
        assert kinds == ({"select", "number"} if model == "r2449k" else {"select"})
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

        make = coordinator_module.DreameVacuumDevice

        def without_maps(*args, **kwargs):
            device = make(*args, **kwargs)
            maps = device._map_manager
            maps._saved_map_data, maps._map_list, maps._map_data, maps._selected_map_id = {}, [], None, None
            maps._map_list_object_name = "liste"
            return device

        with patch.object(coordinator_module, "DreameVacuumDevice", without_maps):
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
        assert _entities(hass, entry) == before

        # Le compte répond : une pièce et un étage ont vraiment disparu entre-temps.
        maps = robots[-1]._map_manager
        with cloud(maps, listed=(1,)):
            maps.update()
        del maps._saved_map_data[1].segments[3]
        entry.runtime_data.async_set_updated_data()
        await hass.async_block_till_done()
        gone = before - _entities(hass, entry)
        assert gone == {e for e in before if "_room_3_" in e or e.endswith("_map_2")} and gone
        assert registry.async_get("select.mon_salon").name == "Mon salon"
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
