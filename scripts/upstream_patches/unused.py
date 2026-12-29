"""Code mort du pilote amont : définitions que rien n'appelle, images que rien n'affiche, imports et
variables qui ne servent pas.

Passe en dernier, sur le code définitif. Si l'amont se met à se servir de l'une de ces définitions,
la synchro échoue : la retirer alors de la liste. Les méthodes publiques du robot n'y figurent pas,
même jamais citées : des entités et des actions les appellent par leur nom (`set_…`, `…_name`)."""

from __future__ import annotations

import ast
import re
from collections import defaultdict
from pathlib import Path

from .tools import OWN, WORK, defined_names, drop, edit, fail, replace_once

UNUSED = {
    "dreame/device.py": ("DreameVacuumDevice._update_self_clean_time",),
    "dreame/map.py": (
        "DreameMapVacuumMapManager._request_t_map",
        "DreameMapVacuumMapManager._request_w_map",
        "DreameMapVacuumMapManager.set_device_docked",
        "DreameVacuumMapDecoder._read_int_16",
        "DreameVacuumMapDecoder._read_int_8_le",
    ),
    "dreame/protocol.py": ("DreameVacuumMiHomeCloudProtocol.generate_signature",),
    "dreame/types.py": (
        "ALine",
        "Angle",
        "ATTR_CENTER",
        "ATTR_OUTLINE",
        "ATTR_SIZE_TYPE",
        "CLine",
        "FURNITURE_TYPE_TO_DIMENSIONS",
        "FURNITURE_V2_TYPE_MIJIA_TO_DIMENSIONS",
        "FURNITURE_V2_TYPE_TO_DIMENSIONS",
        "LineCoord",
        "Paths",
        "Segment.name_list",
    ),
}

NO_NAME = ("            except Exception as ex:\n", "            except Exception:\n")
# Variables jamais lues, messages sans valeur à insérer, branche impossible : texte amont, texte livré.
LEFTOVERS = {
    "number.py": (
        ("        result = False\n\n", ""),
        ("            result = await self._try_command(\"Unable", "            await self._try_command(\"Unable"),
        ("            result = await self._try_command(\n", "            await self._try_command(\n"),
    ),
    "dreame/device.py": (
        (
            "                    self._request_properties(properties)\n                except Exception as ex:\n",
            "                    self._request_properties(properties)\n                except Exception:\n",
        ),
        (
            NO_NAME[0] + "                if self._dirty_ai_data.get(prop.name) is dirty:\n",
            NO_NAME[1] + "                if self._dirty_ai_data.get(prop.name) is dirty:\n",
        ),
    ),
    "dreame/map.py": (
        (
            NO_NAME[0] + '                _LOGGER.warning(\n                    "History map decoding failed: %s",\n',
            NO_NAME[1] + '                _LOGGER.warning(\n                    "History map decoding failed: %s",\n',
        ),
        (
            "                            except Exception as ex:\n"
            '                                _LOGGER.error("Parse saved map failed: %s", traceback.format_exc())\n',
            "                            except Exception:\n"
            '                                _LOGGER.error("Parse saved map failed: %s", traceback.format_exc())\n',
        ),
        ("                segment_ids = [int(k) for k in map_data.segments.keys()] if map_data.segments else []\n", ""),
        ("                new_segments = []\n", ""),
    ),
    "dreame/types.py": (
        # Comparaison inversée (« égales » si elles diffèrent), que rien n'appelle.
        (
            "    def __eq__(self: RecoveryMapInfo, other: RecoveryMapInfo) -> bool:\n"
            "        return self.date != other.date or self.map_id != other.map_id or self.object_name != other.object_name\n"
            "\n",
            "",
        ),
    ),
    "dreame/protocol.py": (
        ('_LOGGER.error(f"2FA failed: identity/list endpoint failed!")', '_LOGGER.error("2FA failed: identity/list endpoint failed!")'),
        (
            "            if response is None or response.status_code != 200:\n"
            '                _LOGGER.error(f"2FA failed: Final STS connection failed!")\n',
            "            if response is None:\n"
            '                _LOGGER.error("2FA failed: Final STS connection failed!")\n',
        ),
    ),
}
IMAGES = "dreame/resources.py"
PACKAGE = "dreame/__init__.py"


def drop_unused() -> None:
    for file, changes in LEFTOVERS.items():

        def fn(t: str, file=file, changes=changes) -> str:
            for old, new in changes:
                t = replace_once(t, old, new, file)
            return t

        edit(WORK / file, fn)
    for file, names in UNUSED.items():
        edit(WORK / file, lambda t, file=file, names=names: drop(t, file, *names))
    images_by_name()
    prune_imports(generated())
    prune_imports([WORK / PACKAGE])  # Ensuite : il ne fait que présenter les noms dont les autres se servent
    used = words_of_the_driver()
    back = sorted(name for names in UNUSED.values() for name in names if name.rpartition(".")[2] in used)
    if back:
        fail(f"définitions retirées mais encore utilisées par l'amont : {back}")
    drop_unused_images(used)


def generated() -> list[Path]:
    """Modules venus de l'amont, sauf le paquet du pilote, qui ne fait que présenter les autres."""
    ours = {WORK / name for name in OWN}
    return [p for p in sorted(WORK.rglob("*.py")) if not ours & {p, *p.parents} and p != WORK / PACKAGE]


def words_of_the_driver() -> set[str]:
    """Mots de tout le code Python livré, images exceptées."""
    paths = [path for path in WORK.rglob("*.py") if path != WORK / IMAGES]
    return set(re.findall(r"\w+", "\n".join(path.read_text(encoding="utf-8") for path in paths)))


def images_by_name() -> None:
    """Images de la carte : importées par leur nom. L'amont importe tout le fichier (`import *`) : une
    faute de frappe ne se voyait qu'au moment de dessiner."""
    images = {name for node in ast.parse((WORK / IMAGES).read_text(encoding="utf-8")).body for name in defined_names(node)}

    def fn(t: str) -> str:
        names = "".join(f"    {name},\n" for name in sorted(images & names_read(ast.parse(t))))
        return replace_once(t, "from .resources import *\n", f"from .resources import (\n{names})\n", "dreame/map.py")

    edit(WORK / "dreame" / "map.py", fn)


def drop_unused_images(used: set[str]) -> None:
    def fn(t: str) -> str:
        names = {name for node in ast.parse(t).body for name in defined_names(node)}
        return drop(t, IMAGES, *sorted(names - used))

    edit(WORK / IMAGES, fn)


def names_read(tree: ast.Module) -> set[str]:
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}


def taken_from_others() -> dict[Path, set[str]]:
    """Pour chaque module, les noms que les autres en importent."""
    taken = defaultdict(set)
    for path in WORK.rglob("*.py"):
        if path == WORK / IMAGES:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.level:
                source = path.parents[node.level - 1].joinpath(*(node.module or "").split("."))
                source = source / "__init__.py" if source.is_dir() else source.with_suffix(".py")
                taken[source] |= {alias.name for alias in node.names}
    return taken


def prune_imports(paths: list[Path]) -> None:
    """Retire des imports de ces modules les noms dont ni eux ni un autre ne se servent."""
    taken = taken_from_others()

    def fn(t: str, path: Path) -> str:
        tree, lines = ast.parse(t), t.split("\n")
        needed = names_read(tree) | taken[path]
        for node in reversed(tree.body):
            if not isinstance(node, (ast.Import, ast.ImportFrom)) or getattr(node, "module", None) == "__future__":
                continue
            kept = [alias for alias in node.names if (alias.asname or alias.name.partition(".")[0]) in needed]
            if len(kept) == len(node.names):
                continue
            new = []
            if kept:
                names = [f"{alias.name} as {alias.asname}" if alias.asname else alias.name for alias in kept]
                head = f"from {'.' * node.level}{node.module or ''} import " if isinstance(node, ast.ImportFrom) else "import "
                several = node.end_lineno > node.lineno
                new = [f"{head}(", *(f"    {name}," for name in names), ")"] if several else [head + ", ".join(names)]
            lines[node.lineno - 1 : node.end_lineno] = new
        return "\n".join(lines)

    for path in paths:
        if path != WORK / IMAGES:
            edit(path, lambda t, path=path: fn(t, path))
