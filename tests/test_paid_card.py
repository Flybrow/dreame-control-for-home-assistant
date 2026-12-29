"""Dreame Vacuum Card (payante, non reprise) : rien ne reste de ce qui ne servait qu'à elle."""

import ast
import json
import re
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parent.parent / "custom_components" / "dreame_control"
# config_flow.py écarte la clé de licence des réglages importés ; les diagnostics la masquent.
KEY_READERS = {"config_flow.py", "diagnostics.py"}


def _code():
    return {
        path.relative_to(PACKAGE).as_posix(): path.read_text(encoding="utf-8")
        for path in PACKAGE.rglob("*.py")
        if path.name != "resources.py" and "control" not in path.relative_to(PACKAGE).parts[:-1]
    }


@pytest.mark.parametrize(
    "leftover",
    [
        r"tasshack\.com",
        r"\bimport_module\b",  # chargement du module de la carte, absent ici
        r"\bfrontend is (not )?None\b",
        r"\bFRONTEND\b",
        r"(?i)\bdvc\b|_dvc\b|\bCONF_DVC_KEY\b",
        r"\bCameraResourcesView\b|\bCameraDataView\b|\bCameraObstacleHistoryView\b",
        r"\binclude_resources\b|\bget_resources\b|\bMapRendererResources\b",
        r"map_data_string\b|\bself\._map_data_json\(|\bobstacle_history_image\b",
    ],
)
def test_nothing_is_left_of_the_paid_card(leftover):
    found = {name: re.findall(rf".*(?:{leftover}).*", text)[:2] for name, text in _code().items() if re.search(leftover, text)}
    assert found == {}


def test_licence_key_is_only_dropped_or_hidden():
    assert {name for name, text in _code().items() if "dvc_key" in text} == KEY_READERS


def test_no_text_of_the_paid_card_is_shipped():
    for path in (PACKAGE / "translations").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        text = json.dumps({part: data[part] for part in ("config", "options")}, ensure_ascii=False)
        assert "dvc" not in text and "invalid_key" not in text, path.name


def test_every_shipped_image_is_used():
    """Images du pilote (27 Mo) : aucune n'est livrée pour rien."""
    tree = ast.parse((PACKAGE / "dreame" / "resources.py").read_text(encoding="utf-8"))
    names = {node.target.id for node in tree.body if isinstance(node, ast.AnnAssign)}
    names |= {target.id for node in tree.body if isinstance(node, ast.Assign) for target in node.targets}
    assert len(names) > 50
    used = set(re.findall(r"\w+", "\n".join(_code().values())))
    assert sorted(names - used) == []
