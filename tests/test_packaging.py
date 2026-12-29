"""Paquet installé par HACS (seul custom_components/dreame_control/ est copié) : avis de
licence présents et identiques aux originaux du dépôt, manifeste, code et données lisibles."""

import ast
import base64
import gzip
import json
import re
from importlib.metadata import version
from io import BytesIO
from pathlib import Path

from packaging.requirements import Requirement
from PIL import ImageFont

from custom_components.dreame_control.dreame.const import load_device_info
from custom_components.dreame_control.dreame.resources import MAP_FONT, MAP_FONT_LIGHT

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "custom_components" / "dreame_control"
LF = bytes((10,))
CRLF = bytes((13, 10))


def _text(path: Path) -> bytes:
    return path.read_bytes().replace(CRLF, LF)


def test_licence_notices_shipped_in_package():
    for root_name, package_name in (
        ("LICENSE", "LICENSE"),
        ("THIRD_PARTY_NOTICES", "THIRD_PARTY_NOTICES"),
        ("upstream/LICENSE", "LICENSE.upstream"),
    ):
        assert (PACKAGE / package_name).exists(), package_name
        assert _text(PACKAGE / package_name) == _text(ROOT / root_name), package_name


def test_third_party_notices_cover_bundled_libraries():
    notices = _text(ROOT / "THIRD_PARTY_NOTICES").decode("utf-8")
    # Bibliothèques réellement incluses dans le bundle de l'interface.
    for needle in ("Lit", "BSD-3-Clause", "Copyright (c) 2017 Google LLC", "@mdi/js", "Apache License 2.0", "Tasshack"):
        assert needle in notices, needle
    # Apache-2.0 §4(a) : une copie du texte de la licence accompagne les icônes.
    for needle in ("TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION", "END OF TERMS AND CONDITIONS"):
        assert needle in notices, needle


def test_third_party_notices_cover_the_fonts_of_the_map():
    """Polices embarquées : leur nom, leur auteur et le texte de leur licence (l'OFL et Apache 2.0 le demandent)."""
    notices = _text(ROOT / "THIRD_PARTY_NOTICES").decode("utf-8")
    for data, licence in ((MAP_FONT, "SIL OPEN FONT LICENSE Version 1.1"), (MAP_FONT_LIGHT, "Apache License")):
        family, _style = ImageFont.truetype(BytesIO(gzip.decompress(base64.b64decode(data))), 10).getname()
        assert family in notices and licence in notices, family
    for needle in ("Copyright 2011 Google Inc.", "2014-2019 Adobe", "PREAMBLE", "PERMISSION & CONDITIONS", "TERMINATION"):
        assert needle in notices, needle


def _encoded(path: Path) -> list[bytes]:
    """Textes en base64 d'un module, décodés."""
    literals = (node.value for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, ast.Constant))
    return [base64.b64decode(v) for v in literals if isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9+/]{100,}={0,2}", v)]


def test_only_pictures_and_fonts_are_encoded():
    """Code ou données en base64 : une relecture ne les voit pas. L'amont y garde un JavaScript, la table des
    modèles et une carte ; ici, il ne reste que les images et les polices."""
    found = {path.name: _encoded(path) for path in PACKAGE.rglob("*.py")}
    pictures = found.pop("resources.py")
    assert len(pictures) > 400
    for data in pictures:
        assert data.startswith(b"\x89PNG") or ImageFont.truetype(BytesIO(gzip.decompress(data)), 10)
    assert not any(found.values()), [name for name, data in found.items() if data]


def test_table_of_the_models():
    """Lue par la configuration et par le robot : chaque modèle y a sa famille, ses capacités et sa clé."""
    families, capabilities, keys, models = load_device_info()
    assert len(models) > 700
    for model, family in models.items():
        _brand, _support, index, *key = families[family]
        assert index < len(capabilities) and all(number < len(keys) for number in key), model
    assert len((PACKAGE / "dreame" / "device_info.json").read_text(encoding="utf-8").splitlines()) > len(models)


def test_debug_log_does_not_turn_on_the_library():
    """Bibliothèque déclarée dans `loggers` : « Activer le journal de débogage » l'active aussi. Celle du robot écrit
    ses messages entiers (jeton, Wi-Fi, plan, noms des pièces), et ce journal est joint aux rapports publics."""
    assert "loggers" not in json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))


def test_manifest_declares_what_the_code_uses():
    """Bibliothèques : jamais n'importe quelle version (une ancienne mini-racer ne se fermait pas), jamais une
    version figée, partagée avec HA et d'autres intégrations. Dépendances : celles dont le code se sert."""
    manifest = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))
    for line in manifest["requirements"]:
        requirement = Requirement(line)
        assert [bound.operator for bound in requirement.specifier] == [">="], line
        assert version(requirement.name) in requirement.specifier, line
    code = "\n".join(path.read_text(encoding="utf-8") for path in PACKAGE.rglob("*.py"))
    for name in manifest["dependencies"] + manifest["after_dependencies"]:
        assert re.search(rf'homeassistant\.components(\.| import [^\n]*\b){name}\b|"{name}"', code), name
    assert "lovelace" not in manifest["after_dependencies"]
    assert manifest["integration_type"] == "device"
    assert manifest["categories"] == ["appliances_cleaning.cleaning"]
