"""Documentation : elle suit le code (version, Home Assistant minimal, actions), ses images et ses liens
existent, et les deux langues ont les mêmes parties. En-tête animé : affichable par GitHub."""

import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "custom_components" / "dreame_control"
REPOSITORY = "Flybrow/dreame-control-for-home-assistant"
PAGES = ("README", "FEATURES", "CONTRIBUTING", "CHANGELOG")
FILES = [f"{page}{suffix}" for page in PAGES for suffix in (".md", ".fr.md")]
# Images gardées sans être dans ces pages : l'aperçu du dépôt, envoyé à la main dans les réglages GitHub, et
# celles du README des versions déjà publiées, que HACS affiche tant qu'elles sont installées.
KEPT = {"assets/social-preview.png"} | {
    f"assets/{folder}{name}" for folder in ("", "en/") for name in ("demo.gif", "clean-dark.png")
}
SVG = "{http://www.w3.org/2000/svg}"


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _images(text: str) -> list[str]:
    """Fichiers du dépôt cités par leur adresse complète (HACS affiche le README hors de GitHub)."""
    return re.findall(rf"https://raw\.githubusercontent\.com/{REPOSITORY}/main/([^)\s\"]+)", text)


def _headings(text: str) -> list[tuple[int, str]]:
    """Titres d'une page (niveau, texte), hors blocs de code."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    return [(len(level), title) for level, title in re.findall(r"^(#+) (.+?)\s*$", text, flags=re.M)]


def _anchors(name: str) -> set[str]:
    """Ancres que GitHub donne aux titres : minuscules, sans ponctuation, espaces en tirets."""
    seen: Counter[str] = Counter()
    anchors = set()
    for _, title in _headings(_read(name)):
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        anchors.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
        seen[slug] += 1
    return anchors


@pytest.mark.parametrize("name", ["README.md", "README.fr.md"])
def test_readme_versions(name):
    text = _read(name)
    version = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))["version"]
    assert re.findall(r"\*\*Version ([\d.]+)\*\*", text) == [version]
    minimum = json.loads(_read("hacs.json"))["homeassistant"].removesuffix(".0")
    assert re.search(rf"Home Assistant \((version )?{re.escape(minimum)}\s", text)


@pytest.mark.parametrize("name", FILES)
def test_images_and_links_exist(name):
    text = _read(name)
    missing = [path for path in _images(text) if not (ROOT / path).is_file()]
    for target in re.findall(r"\]\((?!https?:|mailto:)([^)\s]+)\)", text):
        path, _, anchor = target.partition("#")
        if path and not (ROOT / path).exists():
            missing.append(target)
        elif anchor and anchor not in _anchors(path or name):
            missing.append(target)
    assert not missing


def test_no_unused_image():
    used = {image for name in FILES for image in _images(_read(name))}
    images = {path.relative_to(ROOT).as_posix() for path in (ROOT / "assets").rglob("*") if path.is_file()}
    assert images - used == KEPT


@pytest.mark.parametrize("page", PAGES)
def test_both_languages_have_the_same_parts(page):
    english, french = _read(f"{page}.md"), _read(f"{page}.fr.md")
    assert [level for level, _ in _headings(english)] == [level for level, _ in _headings(french)]
    for line in (r"^ *- ", r"^\|", r"^\d+\. "):
        assert len(re.findall(line, english, flags=re.M)) == len(re.findall(line, french, flags=re.M)), line
    assert [image.replace("assets/en/", "assets/") for image in _images(english)] == _images(french)


@pytest.mark.parametrize("name", ["FEATURES.md", "FEATURES.fr.md"])
def test_documented_actions_are_the_real_ones(name):
    registered = re.findall(r'async_register_entity_service\(\s*"(\w+)"', (PACKAGE / "vacuum.py").read_text(encoding="utf-8"))
    described = yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8"))
    # Zones basses : action enregistrée, mais que le pilote refuse toujours.
    actions = {*registered, *described} - {"vacuum_set_low_lying_area"}
    assert set(re.findall(r"`(?:dreame_control\.)?(vacuum_\w+)`", _read(name))) == actions


@pytest.mark.parametrize("name", ["header.svg", "en/header.svg"])
def test_header_is_a_self_contained_image(name):
    """GitHub affiche l'en-tête comme une image : ni script, ni ressource extérieure, ni police à charger."""
    path = ROOT / "assets" / name
    # Chargée à chaque visite du dépôt.
    assert path.stat().st_size < 600_000
    text = path.read_text(encoding="utf-8")
    root = ElementTree.fromstring(text)
    tags = Counter(element.tag.removeprefix(SVG) for element in root.iter())
    assert not {"script", "foreignObject", "text", "a", "use"} & set(tags)
    attributes = [(key, value) for element in root.iter() for key, value in element.attrib.items()]
    assert not [key for key, _ in attributes if key.startswith("on")]
    links = [value for key, value in attributes if key.endswith("href")]
    assert len(links) == tags["image"] > 0
    assert all(link.startswith("data:image/webp;base64,") for link in links)
    style = root.find(f"{SVG}style").text
    assert not re.search(r"@import|@font-face", style)
    assert set(re.findall(r"url\(([^)]*)\)", style + "".join(value for key, value in attributes if not key.endswith("href")))) <= {
        f"#{element.get('id')}" for element in root.iter() if element.get("id")
    }
    # Chaque animation existe, et s'arrête si le système demande moins d'animations.
    assert set(re.findall(r"animation-name:(\w+)", style)) == set(re.findall(r"@keyframes (\w+)", style))
    assert "@media (prefers-reduced-motion:reduce){*{animation:none!important}" in style
