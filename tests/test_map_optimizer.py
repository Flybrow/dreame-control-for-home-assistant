"""Nettoyage de l'image d'une carte : le JavaScript amont, livré en clair et vraiment exécuté."""

import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from custom_components.dreame_control.dreame import map as driver, resources
from custom_components.dreame_control.dreame.types import MapData, MapImageDimensions

WALL, FLOOR = 255, 253


def _noisy_map():
    data = MapData()
    data.map_id = data.frame_id = 1
    data.dimensions = MapImageDimensions(0, 0, 60, 60, 50)
    data.pixel_type = np.zeros((60, 60), np.uint8)
    data.pixel_type[5:55, 5:55] = WALL
    data.pixel_type[6:54, 6:54] = FLOOR
    data.pixel_type[30, 30] = WALL  # point isolé : bruit du télémètre
    data.need_optimization = True
    return data


def test_map_image_is_cleaned_by_the_script_we_ship():
    cleaned = driver.DreameVacuumMapOptimizer().optimize(_noisy_map()).optimized_pixel_type
    assert (cleaned[30, 30], cleaned[20, 20], cleaned[1, 1]) == (FLOOR, FLOOR, 0)
    assert WALL in cleaned


def test_script_can_be_read():
    # L'amont le garde en base64 : invisible à la relecture.
    assert not hasattr(resources, "MAP_OPTIMIZER_JS")
    script = Path(driver.__file__).with_name("map_optimizer.js").read_text(encoding="utf-8")
    assert "var optimize = function" in script
    assert len(script.splitlines()) > 500


def test_engine_is_closed_with_the_robot():
    """Avant : le moteur JavaScript et son fil restaient ouverts jusqu'au passage du ramasse-miettes."""
    maps = driver.DreameMapVacuumMapManager(SimpleNamespace())
    before = set(threading.enumerate())
    assert maps.optimizer.optimize(_noisy_map()).optimized_pixel_type is not None
    assert set(threading.enumerate()) - before
    maps.disconnect()
    assert not set(threading.enumerate()) - before
    # Un dessin demandé pendant la fermeture n'en ouvre pas un autre.
    assert maps.optimizer.optimize(_noisy_map()).optimized_pixel_type is None
    assert not set(threading.enumerate()) - before
