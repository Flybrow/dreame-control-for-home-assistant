"""Listes écrites des deux côtés (serveur Python, interface TypeScript).

Elles ne peuvent pas être partagées par du code : ce test lit les sources de l'interface et
échoue dès qu'un côté change sans l'autre.
"""

import re
from pathlib import Path

from custom_components.dreame_control.control import agenda, local_map

FRONTEND = Path(__file__).parents[1] / "frontend" / "src"


def _strings(path: str, pattern: str) -> list[str]:
    """Chaînes entre guillemets du bloc capturé par `pattern` (premier groupe)."""
    m = re.search(pattern, (FRONTEND / path).read_text(encoding="utf-8"), re.S)
    assert m, f"motif introuvable dans {path} : {pattern}"
    return re.findall(r'"([^"]*)"', m.group(1))


def test_weekdays():
    assert tuple(_strings("views/days.ts", r"export const WEEKDAYS: readonly string\[\] = \[(.*?)\]")) == agenda.WEEKDAYS


def test_image_prefix():
    assert _strings("api.ts", r"export const IMAGE_PREFIX = (\"[^\"]*\")") == [local_map.IMAGE_PREFIX]
