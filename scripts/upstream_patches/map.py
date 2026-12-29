"""Cartes du pilote amont (dreame/map.py) : journal, image d'un robot déconnecté, version restaurée,
icônes, couleur demandée ; nettoyage de l'image, dont le moteur JavaScript est fermé avec le robot."""

from __future__ import annotations

import re

from .tools import ROOT_URL, WORK, drop, edit, fail, replace_once

# Nettoyage de l'image réécrit en Python par l'amont, jamais choisi : le JavaScript est toujours là.
PYTHON_OPTIMIZER = (
    "_clean_wall", "_obstacle_data", "_find_first_empty_point", "_find_zero_point", "_fill_map_data", "_denoise",
    "_update_border_value", "_fill_cross_line", "_check_intersect", "_find_original_points", "_add_line",
    "_find_bounds", "_fill_map_data_2", "_link_adjacent_areas", "_fill_angle", "_find_outline",
    "_find_obstacle_border", "_clean_small_obstacle", "_calculate_charger_position",
)


def only_the_javascript(t: str) -> str:
    """Retire la version Python du nettoyage de l'image (1 300 lignes), et ce qu'elle seule remplissait :
    la position corrigée de la base."""
    where = "dreame/map.py"
    t = drop(t, where, *(f"DreameVacuumMapOptimizer.{name}" for name in PYTHON_OPTIMIZER))
    t = replace_once(
        t,
        "    def optimize(self, map_data, saved_map_data=None, js_optimizer=True):\n",
        "    def optimize(self, map_data, saved_map_data=None):\n",
        where,
    )
    t = replace_once(
        t,
        "            return self._optimize(map_data, saved_map_data, js_optimizer)\n"
        "\n"
        "    def _optimize(self, map_data, saved_map_data=None, js_optimizer=True):\n",
        "            return self._optimize(map_data, saved_map_data)\n"
        "\n"
        "    def _optimize(self, map_data, saved_map_data=None):\n",
        where,
    )
    script = re.compile(
        r"                if js_optimizer:\n"
        r"(?P<script>.*?)"
        r"\n                        if result\[2\] and map_data\.charger_position:\n"
        r"                            charger = result\[2\]\n"
        r"                            # [^\n]*\n"
        r"                else:\n"
        r"                    width = map_data\.dimensions\.width\n"
        r".*?"
        r"                    self\._merge_saved_map_data\(map_data, saved_map_data, original_data\)\n",
        re.S,
    )
    t, count = script.subn(lambda found: re.sub(r"(?m)^    ", "", found["script"]), t)
    if count != 1:
        fail(f"nettoyage de l'image : code inattendu dans {where}")
    t = replace_once(
        t,
        "    def _merge_saved_map_data(self, map_data, saved_map_data, original_data=None):\n",
        "    def _merge_saved_map_data(self, map_data, saved_map_data):\n",
        where,
    )
    t, count = re.subn(
        r"            if original_data is not None:\n.*?\n(?=            map_data\.optimized_pixel_type = pixel_type\n)", "", t, flags=re.S
    )
    if count != 1:
        fail(f"fusion des cartes : code inattendu dans {where}")
    for line in (
        "                        map_data.optimized_charger_position = copy.deepcopy(self._map_data.optimized_charger_position)\n",
        "                    self._map_data.optimized_charger_position = None\n",
        "                if map_data.optimized_charger_position is not None:\n"
        "                    map_data.charger_position = map_data.optimized_charger_position\n",
    ):
        t = replace_once(t, line, "", where)
    return t


def base_where_it_is() -> None:
    """Suite de `only_the_javascript` : lectures de la position corrigée de la base, jamais remplie."""

    def device(t: str) -> str:
        t = replace_once(t, "                render_map_data.optimized_charger_position = None\n", "", "dreame/device.py")
        return replace_once(
            t,
            "                if render_map_data.optimized_charger_position is not None:\n"
            "                    render_map_data.charger_position = render_map_data.optimized_charger_position\n",
            "",
            "dreame/device.py",
        )

    def types(t: str) -> str:
        t = replace_once(t, "        self.optimized_charger_position: Optional[Point] = None\n", "", "dreame/types.py")
        return replace_once(
            t,
            "            attributes_list[ATTR_CHARGER] = (\n"
            "                self.optimized_charger_position\n"
            "                if self.optimized_charger_position is not None\n"
            "                else self.charger_position\n"
            "            )\n",
            "            attributes_list[ATTR_CHARGER] = self.charger_position\n",
            "dreame/types.py",
        )

    edit(WORK / "dreame" / "device.py", device)
    edit(WORK / "dreame" / "types.py", types)


def engine_closed_with_the_robot(t: str) -> str:
    """Moteur JavaScript (V8, et le fil qui l'anime) : fermé quand on quitte le robot. L'amont le laissait
    au ramasse-miettes ; un dessin en cours à ce moment-là n'en rouvre pas un."""
    where = "dreame/map.py"
    t = replace_once(
        t,
        "class DreameVacuumMapOptimizer:\n"
        "    def __init__(self) -> None:\n"
        "        self._js_optimizer = None\n"
        "        self._lock = threading.Lock()\n",
        "class DreameVacuumMapOptimizer:\n"
        "    def __init__(self) -> None:\n"
        "        self._js_optimizer = None\n"
        "        self._lock = threading.Lock()\n"
        "        self._closed = False\n"
        "\n"
        "    def close(self) -> None:\n"
        '        """Free the JavaScript engine: the robot is gone."""\n'
        "        with self._lock:\n"
        "            self._closed = True\n"
        "            if self._js_optimizer is not None:\n"
        "                self._js_optimizer.close()\n"
        "                self._js_optimizer = None\n",
        where,
    )
    t = replace_once(
        t,
        "            return self._optimize(map_data, saved_map_data)\n",
        "            return map_data if self._closed else self._optimize(map_data, saved_map_data)\n",
        where,
    )
    return replace_once(
        t,
        '        """Disconnect from map and cancel timers"""\n        self._disconnected = True\n',
        '        """Disconnect from map and cancel timers"""\n        self._disconnected = True\n        self.optimizer.close()\n',
        where,
    )


def icons_when_drawing(t: str) -> str:
    """Icônes des réglages (une trentaine d'images) et image par défaut : décodées au premier dessin,
    dans l'exécuteur. L'amont le faisait à la création de chaque caméra, dans la boucle d'événements :
    Home Assistant y perdait un quart de seconde au démarrage, puis à chaque étage ajouté."""
    where = "dreame/map.py"
    start = "        if self.icon_set == 2:\n            repeats = MAP_ICON_REPEATS_MIJIA\n"
    end = "    def _text(self, key: str) -> str:\n"
    if t.count(start) != 1 or t.count(end) != 1:
        fail(f"icônes des réglages introuvables dans {where}")
    before, _, rest = t.partition(start)
    icons, _, after = rest.partition(end)
    t = (
        f"{before}        self._setting_icons_loaded = False\n"
        "\n"
        "    def _load_setting_icons(self) -> None:\n"
        '        """Decode the icons of the room settings, for the first drawing."""\n'
        "        if self._setting_icons_loaded:\n"
        "            return\n"
        "\n"
        f"{start}{icons.rstrip()}\n"
        "        self._setting_icons_loaded = True\n"
        "\n"
        f"{end}{after}"
    )
    t = replace_once(
        t,
        "        if segment.unmapped:\n"
        "            return\n"
        '        new_layer = Image.new("RGBA", layer_size, (255, 255, 255, 0))\n',
        "        if segment.unmapped:\n"
        "            return\n"
        "        self._load_setting_icons()\n"
        '        new_layer = Image.new("RGBA", layer_size, (255, 255, 255, 0))\n',
        where,
    )
    t = replace_once(
        t,
        '        self._default_map_image = Image.open(BytesIO(base64.b64decode(DEFAULT_MAP_DATA_IMAGE))).convert("RGBA")\n'
        "\n",
        "\n"
        "    @cached_property\n"
        "    def _default_map_image(self) -> Image.Image:\n"
        '        return Image.open(BytesIO(base64.b64decode(DEFAULT_MAP_DATA_IMAGE))).convert("RGBA")\n'
        "\n",
        where,
    )
    return replace_once(t, "from functools import cmp_to_key\n", "from functools import cached_property, cmp_to_key\n", where)


def every_room_is_drawn(t: str) -> str:
    """Pièces redessinées toutes ensemble dès que l'une change. L'amont voulait n'en redessiner que
    quelques-unes, mais une virgule de trop rend sa condition toujours vraie : elle est retirée, le
    dessin reste le même."""
    where = "dreame/map.py"
    test = re.compile(
        r"                changed = False\n"
        r"(?P<loop>                for k in sorted\(map_data\.segments\.keys\(\)\):\n"
        r"                    v = map_data\.segments\[k\]\n)"
        r"                    if \(\n"
        r"                        not self\._cache\n"
        r".*?"
        r"                        \),\n"
        r"                    \):\n"
        r"                        changed = True\n"
        r"(?P<draw>.*?)"
        r"\n                if changed:\n"
        r"(?P<combine>                    changes\.append\(layer\)\n[^\n]*_combine_layers\([^\n]*\)\n)",
        re.S,
    )
    t, count = test.subn(
        lambda found: found["loop"] + re.sub(r"(?m)^    ", "", found["draw"]) + "\n" + re.sub(r"(?m)^    ", "", found["combine"]), t
    )
    if count != 1:
        fail(f"dessin des pièces : code inattendu dans {where}")
    return t


def suggested_thresholds(t: str) -> str:
    """Seuils proposés par le robot : leur type était lu dans les zones proposées, et le décodage de la
    carte s'arrêtait là quand il n'y en avait pas ; ceux qu'il ne franchit pas, sous un nom que rien ne lit."""
    where = "dreame/map.py"
    for old, new in (
        ("recommended_threshold_type = recommended_virtual_walls.get(", "recommended_threshold_type = recommended_virtual_thresholds.get("),
        ("map_data.recommended_impassable_thresholds = ", "map_data.recommended_impassible_thresholds = "),
    ):
        t = replace_once(t, old, new, where)
    return t


def steps_of_a_cruise(t: str) -> str:
    """Étapes d'une croisière : leur numéro continuait celui d'une autre liste ; sans elle, le décodage de
    la carte s'arrêtait là."""
    return replace_once(
        t,
        '                for point in data_json["tpointinfo"]:\n'
        "                    index = index + 1\n",
        '                for index, point in enumerate(data_json["tpointinfo"], start=1):\n',
        "dreame/map.py",
    )


def updates_of_a_map(t: str) -> str:
    """Mises à jour de la carte (robots récents). Ce qu'elles retirent n'était lu que si elles ajoutaient
    aussi quelque chose. Une pièce que le robot n'a pas pu nettoyer arrêtait leur lecture : elles n'ont pas
    les pièces. Son repère vient avec la carte entière suivante."""
    where = "dreame/map.py"
    for name in ("obstacles", "low_lying_areas"):
        only_with_additions = re.compile(
            rf"\n                    if map_data\.deleted_{name}:\n(?P<removal>(?:                        [^\n]*\n)+)"
            rf"(?P<whole_list>                else:\n                    current_map_data\.{name} = map_data\.{name}\n)"
        )
        t, count = only_with_additions.subn(
            lambda found, name=name: f"{found['whole_list']}\n"
            f"            if map_data.deleted_{name} and current_map_data.{name}:\n"
            + re.sub(r"(?m)^ {8}", "", found["removal"]),
            t,
        )
        if count != 1:
            fail(f"retraits d'une mise à jour ({name}) : code inattendu dans {where}")
    return replace_once(
        t,
        "            if map_data.blocked_segments and not map_data.cleaning_map and not restored_map:\n",
        "            if (\n"
        "                map_data.blocked_segments\n"
        "                and map_data.segments is not None  ## An update does not have the rooms\n"
        "                and not map_data.cleaning_map\n"
        "                and not restored_map\n"
        "            ):\n",
        where,
    )


def color_of_a_box(t: str) -> str:
    """Couleur du cadre d'un obstacle, donnée dans l'adresse de sa photo : lue par Pillow. L'amont la
    décodait lui-même : mal écrite, elle faisait échouer la page (erreur 500)."""
    where = "dreame/map.py"
    after = "    @staticmethod\n    def get_data(\n"
    t = replace_once(
        drop(t, where, "DreameVacuumMapRenderer.color_to_tuple"),
        after,
        "    @staticmethod\n"
        "    def color_to_tuple(color: str):\n"
        '        """Color of the box drawn on the photo of an obstacle; None, the usual one, if it cannot be read."""\n'
        "        try:\n"
        '            return ImageColor.getcolor(color.strip(), "RGBA") if color else None\n'
        "        except ValueError:\n"
        "            return None\n"
        "\n"
        f"{after}",
        where,
    )
    return replace_once(t, "from PIL import (\n    Image,\n", "from PIL import (\n    Image,\n    ImageColor,\n", where)


def removed_by_an_update() -> None:
    """Obstacles et zones basses retirés par une mise à jour de la carte (robots récents) : lus à chaque
    mise à jour qui en ajoute, mais définis seulement par celles qui en retirent. Le reste de la mise à
    jour (tracé, sol nettoyé, tapis) était perdu, avec une erreur dans le journal."""
    where = "dreame/types.py"

    def fn(t: str) -> str:
        for line, name, key in (
            ("        self.obstacles: Optional[Dict[int, Obstacle]] = None  # Data json: ai_obstacle\n", "obstacles", "ai_obstacle"),
            (
                "        self.low_lying_areas: Optional[List[Polygon]] = None  # Data json: sneak_areas or sneak_areas_end\n",
                "low_lying_areas",
                "sneak_areas",
            ),
        ):
            declared = f"        self.deleted_{name}: Optional[List[int]] = None  # Data json: diff.deleteContent.{key}\n"
            t = replace_once(t, line, line + declared, where)
        return t

    edit(WORK / "dreame" / "types.py", fn)


def patch_map() -> None:
    base_where_it_is()
    removed_by_an_update()
    where = "dreame/map.py"

    def fn(t: str) -> str:
        for change in (
            only_the_javascript,
            engine_closed_with_the_robot,
            icons_when_drawing,
            every_room_is_drawn,
            suggested_thresholds,
            steps_of_a_cruise,
            updates_of_a_map,
            color_of_a_box,
        ):
            t = change(t)
        # Carte illisible (téléchargement coupé, chiffrement inconnu) : l'amont écrivait la carte
        # entière dans le journal, avec sa clé. C'est le plan du logement et le nom des pièces, que
        # l'on recopie ensuite dans un rapport d'erreur public. Sa taille suffit.
        t = replace_once(
            t,
            '                _LOGGER.error("Map data decompression failed: %s\\n%s", ex, raw_data)\n',
            '                _LOGGER.error("Map data decompression failed: %s (%d characters)", ex, len(raw_data))\n',
            where,
        )
        # Le message voisin renvoie vers les rapports d'erreur de ce projet, pas ceux de l'amont.
        t = replace_once(
            t,
            "https://github.com/Tasshack/dreame-vacuum/issues/new?assignees=Tasshack&labels=bug"
            "&template=bug_report.md&title=Map%20data%20decryption%20failed",
            f"{ROOT_URL}/issues",
            where,
        )
        # Version restaurée sans avoir été affichée : son fichier est lu par le gestionnaire de cartes
        # (l'éditeur n'a pas cette méthode : l'ancienne carte restait affichée jusqu'à la suivante).
        t = replace_once(
            t,
            "response = self._get_interim_file_data(recovery_map_info.map_object_name)",
            "response = self.map_manager._get_interim_file_data(recovery_map_info.map_object_name)",
            where,
        )
        # Données de la carte (JSON) d'un robot déconnecté : une image brute, que HA ne sait pas envoyer.
        return replace_once(
            t,
            "    def disconnected_map_image(self) -> bytes:\n        return self._default_map_image\n",
            "    def disconnected_map_image(self) -> bytes:\n        return self.default_map_image\n",
            where,
        )

    edit(WORK / "dreame" / "map.py", fn)
