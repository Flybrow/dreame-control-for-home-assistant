"""Données que l'amont garde en base64, livrées en clair pour qu'une relecture les voie : nettoyage de
l'image des cartes (JavaScript), table des modèles, carte montrée quand le robot n'en a pas.

Restent en base64 : des images et deux polices (dreame/resources.py)."""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import re
import zlib
from functools import partial

from .tools import OVERLAY, WORK, defined_names, drop, edit, fail, replace_once

# Nettoyage de l'image des cartes : JavaScript amont, tel qu'il est mis en forme dans overlay/.
OPTIMIZER = "map_optimizer.js"
OPTIMIZER_SHA256 = "35fcb3f20f9ca2b01da7ea998bc0497b6df1848cb3a5984c707c68a61fa00f2a"
# Table des modèles, dans l'ordre de l'amont.
TABLE = {"families": list, "capabilities": list, "keys": list, "models": dict}
TABLE_FILE = "device_info.json"


def encoded(file: str, name: str) -> bytes:
    """Contenu d'une constante en base64 du pilote."""
    for node in ast.parse((WORK / "dreame" / file).read_text(encoding="utf-8")).body:
        if defined_names(node) == [name]:
            return base64.b64decode(ast.literal_eval(node.value))
    fail(f"{name} introuvable dans dreame/{file}")


def readable_optimizer() -> None:
    """JavaScript dans son fichier. overlay/map_optimizer.js est celui de l'amont, mis en forme avec
    `terser --beautify` ; si l'amont en change, la synchro échoue et il faut le refaire."""
    if hashlib.sha256(encoded("resources.py", "MAP_OPTIMIZER_JS")).hexdigest() != OPTIMIZER_SHA256:
        fail(f"JavaScript amont changé (MAP_OPTIMIZER_JS) : refaire overlay/{OPTIMIZER} et son empreinte")
    (WORK / "dreame" / OPTIMIZER).write_bytes((OVERLAY / OPTIMIZER).read_bytes().replace(b"\r\n", b"\n"))

    def fn(t: str) -> str:
        t = replace_once(t, "import textwrap\n", "import pathlib\nimport textwrap\n", "dreame/map.py")
        return replace_once(
            t,
            'self._js_optimizer.eval(base64.b64decode(MAP_OPTIMIZER_JS).decode("utf-8"))',
            f'self._js_optimizer.eval(pathlib.Path(__file__).with_name("{OPTIMIZER}").read_text(encoding="utf-8"))',
            "dreame/map.py",
        )

    edit(WORK / "dreame" / "map.py", fn)


def laid_out(table: list) -> str:
    """Un élément par ligne : un changement de l'amont se lit dans le diff."""
    if [type(items) for items in table] != list(TABLE.values()):
        fail("table des modèles : forme inattendue (DEVICE_INFO)")
    parts = []
    for name, items in zip(TABLE, table, strict=True):
        if isinstance(items, dict):
            begin, end, lines = "{", "}", [f"{json.dumps(model)}: {json.dumps(family)}" for model, family in items.items()]
        else:
            begin, end, lines = "[", "]", [json.dumps(item) for item in items]
        parts.append(f'  "{name}": {begin}\n    ' + ",\n    ".join(lines) + f"\n  {end}")
    text = "{\n" + ",\n".join(parts) + "\n}\n"
    if list(json.loads(text).values()) != table:
        fail("table des modèles : mise en forme infidèle")
    return text


def readable_device_table() -> None:
    """Table des modèles dans un fichier JSON, lu quand il sert : à la première réponse du robot et à la
    configuration."""
    table = json.loads(zlib.decompress(encoded("const.py", "DEVICE_INFO"), zlib.MAX_WBITS | 32))
    (WORK / "dreame" / TABLE_FILE).write_text(laid_out(table), encoding="utf-8", newline="\n")
    loader = (
        "def load_device_info() -> list:\n"
        '    """Table of the models: families (brand, support, capabilities, key of the maps), capabilities,\n'
        '    keys of the maps, family of each model."""\n'
        f'    table = json.loads(pathlib.Path(__file__).with_name("{TABLE_FILE}").read_text(encoding="utf-8"))\n'
        f"    return [{', '.join(f'table["{name}"]' for name in TABLE)}]\n"
    )

    def const(t: str) -> str:
        t = replace_once(t, "from typing import Final\n", "import json\nimport pathlib\nfrom typing import Final\n", "dreame/const.py")
        return drop(t, "dreame/const.py", "DEVICE_INFO") + "\n\n" + loader

    edit(WORK / "dreame" / "const.py", const)
    for file, imported in (
        ("dreame/__init__.py", "    DEVICE_INFO,\n"),
        ("dreame/device.py", "    DEVICE_INFO,\n"),
        ("flow_base.py", "MAP_ICON_SET_LIST, DEVICE_INFO, VERSION\n"),
    ):
        edit(WORK / file, partial(table_from_its_file, where=file, imported=imported))


def table_from_its_file(t: str, where: str, imported: str) -> str:
    t = t.replace("json.loads(zlib.decompress(base64.b64decode(DEVICE_INFO), zlib.MAX_WBITS | 32))", "load_device_info()")
    t = replace_once(t, imported, imported.replace("DEVICE_INFO", "load_device_info"), where)
    if "DEVICE_INFO" in t:
        fail(f"table des modèles : lecture inattendue dans {where}")
    return t


def readable_default_map() -> None:
    """Carte montrée quand le robot n'en a pas (caméra « données de carte ») : le JSON lui-même."""
    data = encoded("resources.py", "DEFAULT_MAP_DATA").decode("utf-8")
    json.loads(data)
    where = "dreame/resources.py"

    def fn(t: str) -> str:
        t, count = re.subn(r'(?m)^DEFAULT_MAP_DATA: Final = "[^"]+"$', lambda _: f"DEFAULT_MAP_DATA: Final = {data!r}", t)
        if count != 1:
            fail(f"carte par défaut introuvable dans {where}")
        return t

    edit(WORK / "dreame" / "resources.py", fn)
    edit(
        WORK / "dreame" / "map.py",
        lambda t: replace_once(t, "base64.b64decode(DEFAULT_MAP_DATA)\n", "DEFAULT_MAP_DATA\n", "dreame/map.py"),
    )


def patch_readable() -> None:
    readable_optimizer()
    readable_device_table()
    readable_default_map()
