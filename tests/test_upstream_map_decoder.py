"""Carte telle que le robot l'envoie, lue par le décodeur de l'amont (corrigé par la synchro)."""

import pytest

from custom_components.dreame_control.dreame.map import DreameVacuumMapDecoder

from .map_robot import map_frame

OBSTACLE = [100, 100, 1, 0.9]
LOW_AREA = {"id": 4, "roi": [0, 0, 100, 0, 100, 100, 0, 100]}


def _updated(first, update, version=3):
    """Carte (version 3 : robots récents) après une mise à jour : ce que le pilote affiche."""
    whole = DreameVacuumMapDecoder.decode_map_partial(map_frame({"timestamp_ms": 1, **first}), version)
    current, _saved = DreameVacuumMapDecoder.decode_map_data_from_partial(whole)
    time = {"cover": {"timestamp_ms": 2}} if version == 3 else {"timestamp_ms": 2}
    changes = DreameVacuumMapDecoder.decode_map_partial(map_frame({**time, **update}, kind="P", number=2), version)
    return DreameVacuumMapDecoder.decode_p_map_data_from_partial(changes, current)


@pytest.mark.parametrize("added", [{"ai_obstacle": [OBSTACLE]}, {"sneak_areas": [LOW_AREA]}], ids=["obstacle", "zone basse"])
def test_what_an_update_adds_does_not_hide_the_rest_of_it(added, caplog):
    """Robots récents (cartes de version 3) : une mise à jour qui ajoutait un obstacle ou une zone basse sans
    en retirer s'arrêtait là, avec une erreur dans le journal ; le tracé et le sol nettoyé qu'elle apportait
    manquaient jusqu'à la prochaine carte entière."""
    current = _updated({"tr": "S0,0L100,0"}, {"diff": added, "tr": "L100,100"})
    assert "Map Parse Failed" not in caplog.text
    assert len(current.obstacles or current.low_lying_areas) == 1
    assert len(current.path) == 3


def _obstacle(number):
    """Obstacle d'un robot récent, avec son numéro (treizième valeur)."""
    return [100, 100, 130, 0.9, 1000 + number, *[""] * 6, "1", number, *[""] * 4, 0, 0]


@pytest.mark.parametrize("added", [False, True], ids=["retraits seuls", "avec des ajouts"])
def test_what_an_update_removes_leaves_the_map(added):
    """Une mise à jour qui retirait des obstacles ou des zones basses sans en ajouter était ignorée : ils
    restaient sur la carte jusqu'à la prochaine carte entière."""
    diff = {"deleteContent": {"ai_obstacle": [2], "sneak_areas": [4]}}
    if added:
        diff |= {"ai_obstacle": [_obstacle(7)], "sneak_areas": [{**LOW_AREA, "id": 8}]}
    current = _updated(
        {"ai_obstacle": [_obstacle(1), _obstacle(2), _obstacle(3)], "sneak_areas": [LOW_AREA, {**LOW_AREA, "id": 5}]},
        {"diff": diff},
    )
    assert {key: obstacle.index for key, obstacle in current.obstacles.items()} == (
        {"1": 1, "2": 3, "3": 7} if added else {"1": 1, "2": 3}
    )
    assert [area.id for area in current.low_lying_areas] == ([5, 8] if added else [5])


def test_nothing_to_remove_from_a_map_without_obstacles():
    current = _updated({}, {"diff": {"deleteContent": {"ai_obstacle": [2], "sneak_areas": [4]}}, "tr": "S0,0L100,0"})
    assert not current.obstacles and not current.low_lying_areas
    assert len(current.path) == 2


@pytest.mark.parametrize("version", [1, 2, 3])
def test_room_that_could_not_be_cleaned_does_not_hide_the_rest_of_an_update(version, caplog):
    """Pièce que le robot n'a pas pu nettoyer : dans une mise à jour, qui n'a pas les pièces, elle arrêtait la
    lecture. Son repère vient avec la carte entière ; il ne prend la place d'aucun obstacle."""
    current = _updated(
        {"ai_obstacle": [OBSTACLE, [900, 900, 1, 0.9]]},
        {"area_clean_detail": [[4, 5, 10, 10]], "tr": "S0,0L100,0"},
        version,
    )
    assert "Map Parse Failed" not in caplog.text
    assert len(current.path) == 2
    assert [(obstacle.x, obstacle.y) for obstacle in current.obstacles.values()] == [(100, 100), (900, 900)]


def test_room_that_could_not_be_cleaned_is_marked_on_the_whole_map():
    current = _updated({"area_clean_detail": [[4, 5]]}, {})
    (mark,) = current.obstacles.values()
    assert (mark.type.name, mark.segment, mark.x, mark.y) == ("BLOCKED_ROOM", "Room 4", 1025, 1025)


@pytest.mark.parametrize(
    "points",
    [{}, {"pointinfo": {}}, {"pointinfo": {"spoint": [[1, 2, 0, 0]]}}],
    ids=["étapes seules", "sans point", "avec un point enregistré"],
)
def test_steps_of_a_cruise_are_numbered_from_one(points, caplog):
    """Étapes d'une croisière : leur numéro continuait celui d'une autre liste ; sans elle, la lecture de la
    carte s'arrêtait là (ni zones basses, ni pièces, ni rideaux), avec une erreur dans le journal."""
    steps = {"tpointinfo": [[100, 100, 0, 0], [200, 300, 1, 0]]}
    data, _saved = DreameVacuumMapDecoder.decode_map(
        map_frame({"timestamp_ms": 1, **points, **steps, "curtain": {"line": [[0, 0, 100, 0]]}})
    )
    assert "Map Parse Failed" not in caplog.text
    assert {number: (point.x, point.y) for number, point in data.task_cruise_points.items()} == {1: (100, 100), 2: (200, 300)}
    assert len(data.curtains) == 1  # la suite de la carte est lue


@pytest.mark.parametrize("areas", [{}, {"rec_vw": {"type": 1, "rect": []}}], ids=["seuils seuls", "avec des zones"])
def test_suggested_thresholds_are_read_for_themselves(areas, caplog):
    """Seuils proposés par le robot (modèles récents) : leur type était lu dans les zones proposées. Sans
    zone proposée, la lecture de la carte s'arrêtait là : ni rideaux, ni obstacles, ni murs et portes, et
    une erreur dans le journal à chaque carte. Les seuils infranchissables étaient perdus à tous les coups."""
    thresholds = {"type": 3, "vwsl": [[0, 0, 100, 0]], "npthrsd": [[5, 6, 7, 8]]}
    data, _saved = DreameVacuumMapDecoder.decode_map(
        map_frame({"timestamp_ms": 1, **areas, "rec_vws": thresholds, "curtain": {"line": [[0, 0, 100, 0]]}})
    )
    assert "Map Parse Failed" not in caplog.text
    assert data.recommended_threshold_type == 3
    (line,) = data.recommended_impassible_thresholds
    assert (line.x0, line.y0, line.x1, line.y1) == (5, 6, 7, 8)
    assert len(data.curtains) == 1  # la suite de la carte est lue
