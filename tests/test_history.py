"""Historique des zones et murs."""

from types import SimpleNamespace

import pytest

from custom_components.dreame_control.control.history import History, current_restrictions, has_angled_zones
from custom_components.dreame_control.dreame.map import DreameVacuumMapDecoder
from custom_components.dreame_control.dreame.types import MapImageDimensions

from .map_robot import areas, map_frame


def test_current_restrictions():
    map_data = SimpleNamespace(
        virtual_walls=[SimpleNamespace(x0=1, y0=2, x1=3, y1=4)],
        no_go_areas=areas([(10, 20, 30, 40)]),
        no_mopping_areas=[],
    )
    device = SimpleNamespace(status=SimpleNamespace(current_map=map_data))
    assert current_restrictions(device) == {"walls": [[1, 2, 3, 4]], "zones": [[10, 20, 30, 40]], "no_mops": []}


@pytest.mark.parametrize("angle", [[], [0], [30], [45], [90], [135], [300]], ids=str)
def test_angled_zone_is_kept_as_the_rectangle_around_it(angle):
    """Zone en biais : le robot en envoie les coins d'avant la rotation, et l'angle. La version gardée a le
    rectangle qui contient la zone telle qu'elle est sur la carte, comme l'interface l'annonce ; elle avait
    ces coins-là : un couloir interdit en travers de la pièce revenait couché, à côté de ce qu'il protégeait."""
    vw = {"rect": [], "mop": [[1000, 500, 5000, 900, *angle]], "line": []}  # 4 m sur 40 cm
    data, _saved = DreameVacuumMapDecoder.decode_map(map_frame({"timestamp_ms": 1, "vw": vw}))
    (zone,) = data.no_mopping_areas
    drawn = zone.to_img(MapImageDimensions(0, 0, 0, 0, 1), True).as_list()  # contour dessiné, un point par mm
    device = SimpleNamespace(status=SimpleNamespace(current_map=data))
    ((x0, y0, x1, y1),) = current_restrictions(device)["no_mops"]
    assert (x0, x1, y1 - y0) == pytest.approx((min(drawn[::2]), max(drawn[::2]), max(drawn[1::2]) - min(drawn[1::2])), abs=1)
    assert y0 + y1 == 1400  # toujours au même endroit
    assert has_angled_zones(device) is any(angle)


async def test_history_dedupes_and_limits(hass):
    history = History(hass, "entry")
    data = {"walls": [], "zones": [[0, 0, 1, 1]], "no_mops": []}
    await history.async_add(1, data, "edit")
    await history.async_add(1, data, "edit")
    assert len(await history.async_list()) == 1
    for i in range(40):
        await history.async_add(1, {"walls": [[i, 0, 0, 0]], "zones": [], "no_mops": []}, "edit")
    items = await history.async_list()
    assert len(items) == 30
    assert items[0]["data"]["walls"] == [[39, 0, 0, 0]]


async def test_history_import_merges_without_duplicates(hass):
    history = History(hass, "entry")
    await history.async_add(1, {"walls": [[1, 1, 2, 2]], "zones": [], "no_mops": []}, "edit")
    current = (await history.async_list())[0]
    old = {"id": "abc123", "ts": current["ts"] - 100, "map_id": 1, "reason": "edit", "data": {"walls": [], "zones": [], "no_mops": []}}
    assert await history.async_import([old, dict(current)]) == 1
    items = await history.async_list()
    assert [s["id"] for s in items] == [current["id"], "abc123"]
    # Deuxième import du même fichier : rien de nouveau.
    assert await history.async_import([old]) == 0


async def test_history_import_keeps_one_copy_of_a_repeated_version(hass):
    """Même version deux fois dans le fichier (fusion à la main, ré-export) : ajoutée une fois."""
    history = History(hass, "entry")
    old = {"id": "abc123", "ts": 1_700_000_000, "map_id": 1, "reason": "edit", "data": {"walls": [], "zones": [], "no_mops": []}}
    assert await history.async_import([old, dict(old)]) == 1
    assert [s["id"] for s in await history.async_list()] == ["abc123"]


def test_no_restrictions_without_map():
    """Carte pas encore chargée : zones actuelles inconnues (None), pas une liste vide."""
    assert current_restrictions(SimpleNamespace(status=SimpleNamespace(current_map=None))) is None


async def test_versions_survive_a_restart(hass, hass_storage):
    """Version ajoutée ou importée : écrite sur disque, donc retrouvée au redémarrage de HA."""
    data = {"walls": [[1, 1, 2, 2]], "zones": [], "no_mops": []}
    await History(hass, "entry").async_add(3, data, "edit")
    assert [s["data"] for s in await History(hass, "entry").async_list()] == [data]
    old = {"id": "abc123", "ts": 1_700_000_000, "map_id": 3, "reason": "edit", "data": {"walls": [], "zones": [], "no_mops": []}}
    assert await History(hass, "entry").async_import([old]) == 1
    assert [s["id"] for s in await History(hass, "entry").async_list()][-1] == "abc123"


async def test_same_zones_on_two_floors_are_two_versions(hass):
    """Deux étages sans aucune zone : chacun garde sa version d'avant (sinon, rien à annuler sur le second)."""
    history = History(hass, "entry")
    empty = {"walls": [], "zones": [], "no_mops": []}
    await history.async_add(3, empty, "edit")
    await history.async_add(5, empty, "edit")
    assert [s["map_id"] for s in await history.async_list()] == [5, 3]
