"""Code mort du pilote amont : définitions que rien n'appelle, images que rien n'affiche, imports et
variables qui ne servent pas, essais laissés en commentaire.

Passe en dernier, sur le code définitif. Si l'amont se met à se servir de l'une de ces définitions,
la synchro échoue : la retirer alors de la liste. Avant d'en ajouter une, chercher aussi les noms
construits : les entités, les attributs et les actions lisent des `set_…`, `…_name` et `…_list` que
rien ne cite."""

from __future__ import annotations

import ast
import re
import textwrap
from collections import defaultdict
from pathlib import Path

from .tools import OWN, WORK, defined_names, drop, edit, fail, replace_once

UNUSED = {
    "dreame/device.py": (
        "DreameVacuumDevice._update_self_clean_time",
        "DreameVacuumDevice.call_stream_audio_action",
        "DreameVacuumDevice.call_stream_video_action",
        "DreameVacuumDeviceStatus._device_connected",
        "DreameVacuumDeviceStatus.auto_cleaning",
    ),
    "dreame/map.py": (
        "DreameMapVacuumMapManager._request_t_map",
        "DreameMapVacuumMapManager._request_w_map",
        "DreameMapVacuumMapManager.set_device_docked",
        "DreameVacuumMapDecoder._read_int_16",
        "DreameVacuumMapDecoder._read_int_8_le",
    ),
    "dreame/protocol.py": (
        "DreameVacuumDreameHomeCloudProtocol.set_batch_device_datas",
        "DreameVacuumMiHomeCloudProtocol.generate_signature",
        "DreameVacuumMiHomeCloudProtocol.set_batch_device_datas",
        "DreameVacuumProtocol._set_properties_async",
        "DreameVacuumProtocol.set_property_async",
    ),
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
        "MapRendererColorScheme.second_clean_area",
        "Paths",
        "Segment.name_list",
    ),
}

NOT_READ_YET = {
    "ai_outborders_user": "list[list[int]]",
    "ai_outborders": "list[list[int]]",
    "ai_outborders_new": "list[list[int]]",
    "ai_outborders_2d": "list[list[int]]",
    "ai_furniture_warning": "int",
}
# Variables, attributs et clés jamais lus, messages sans valeur à insérer, branche impossible : texte
# amont, texte livré.
LEFTOVERS = {
    "coordinator.py": (
        (
            "        self._device.listen(\n"
            "            self._self_wash_base_status_changed,\n"
            "            DreameVacuumProperty.SELF_WASH_BASE_STATUS,\n"
            "        )\n",
            "",
        ),
        (
            "    def _self_wash_base_status_changed(self, previous_self_wash_base_status=None) -> None:\n"
            "        self._washing = self._device.status.washing\n"
            "\n",
            "",
        ),
        ("        self._washing = None\n", ""),
    ),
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
            "    @property\n"
            "    def sweeping_and_mopping(self) -> bool:\n"
            '        """Returns true when cleaning mode is sweeping and mopping."""\n'
            "        return bool(self.cleaning_mode is DreameVacuumCleaningMode.SWEEPING_AND_MOPPING)\n"
            "\n",
            "",
        ),
    ),
    "dreame/const.py": (
        # Clé citée deux fois, avec la même image.
        (
            "    DreameVacuumErrorCode.DIRTY_TANK_NOT_INSTALLED: 76,\n    DreameVacuumErrorCode.CLEAN_TANK_LEVEL: 105,\n",
            "    DreameVacuumErrorCode.DIRTY_TANK_NOT_INSTALLED: 76,\n",
        ),
    ),
    "dreame/map.py": (
        ("                        point = point\n", ""),
        (
            '                    if "rec_vw" in deleted_objects:\n'
            '                        map_data.deleted_recommended_area_type = deleted_objects["rec_vw"]  ## TODO: Handle this\n',
            "",
        ),
        (
            '            except Exception as ex:\n                _LOGGER.warning(\n                    "History map decoding failed: %s",\n',
            '            except Exception:\n                _LOGGER.warning(\n                    "History map decoding failed: %s",\n',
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
        # Condition remplacée plus bas dans le même dictionnaire : seule la seconde sert.
        (
            "    DreameVacuumProperty.CLEAN_CARPETS_FIRST.name: lambda device: not (\n"
            "        not device.status.carpet_recognition or device.status.carpet_avoidance\n"
            "    ),\n",
            "",
        ),
        ("        self.need_combine = False\n", ""),
        # Meubles et contours de la vue 3D de l'appli : l'amont ne les lit pas encore.
        *((f"        self.{name}: Optional[Any] = None\n", "") for name in NOT_READ_YET),
        *((f"    {name}: {kind} | None = None\n", "") for name, kind in NOT_READ_YET.items()),
        # Nettoyages passés : deux indications du robot que rien ne montre.
        ("        self.clean_again: int = None\n        self.mop_after_sweep: int = None\n", ""),
        ('                if "clt" in props:\n                    self.mop_after_sweep = props.get("clt")\n', ""),
        ('                self.clean_again = props.get("cleanagain")\n', ""),
        # Comparaison inversée (« égales » si elles diffèrent), que rien n'appelle.
        (
            "    def __eq__(self: RecoveryMapInfo, other: RecoveryMapInfo) -> bool:\n"
            "        return self.date != other.date or self.map_id != other.map_id or self.object_name != other.object_name\n"
            "\n",
            "",
        ),
    ),
    "dreame/protocol.py": (
        ("        self._stream_key = None\n", ""),
        (
            "        prop = info[self._strings[9]]\n"
            '        if prop and prop != "":\n'
            "            prop = json.loads(prop)\n"
            "            if self._strings[10] in prop:\n"
            "                self._stream_key = prop[self._strings[10]]\n",
            "",
        ),
        ("                        self.verification_url = None\n                        self.captcha_url = None\n", "                        self.verification_url = None\n"),
        ("            self.verification_url = None\n            self.captcha_url = None\n", "            self.verification_url = None\n"),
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
# Commentaires qui se suivent, lignes vides comprises : l'amont en a une fonction entière.
COMMENTS = re.compile(r"(?m)(?P<block>^ *#.*\n(?:\n*^ *#.*\n)*)(?P<after>\n?)")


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
    for path in generated():
        if path != WORK / IMAGES:
            edit(path, lambda t, path=path: without_commented_code(t, path))


def without_commented_code(t: str, path: Path) -> str:
    """Sans les commentaires qui, une fois leurs « # » ôtés, sont du Python."""

    def fn(found: re.Match[str]) -> str:
        if not is_code(textwrap.dedent(re.sub(r"(?m)^ *#", "", found["block"]))):
            return found[0]
        # Une ligne vide de part et d'autre : une seule reste.
        return "" if t.endswith((":\n", "\n\n"), 0, found.start()) else found["after"]

    new = COMMENTS.sub(fn, t)
    if ast.dump(ast.parse(new)) != ast.dump(ast.parse(t)):
        fail(f"code en commentaire : le code de {path.name} a changé")
    return new


def is_code(text: str) -> bool:
    """Affectation, appel, condition… : une phrase ou une liste de mots n'en sont pas."""
    try:
        body = ast.parse(text).body
    except SyntaxError:
        return False
    return any(not isinstance(node, (ast.AnnAssign, ast.Expr)) or isinstance(node.value, ast.Call) for node in body)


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
