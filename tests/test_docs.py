"""Documentation : elle suit le code (Home Assistant minimal, actions), ses images et ses liens existent, et
les deux langues ont les mêmes parties. Images dessinées (en-tête animé, boutons, icônes) : affichables par
GitHub."""

import json
import re
from collections import Counter
from html import unescape
from html.parser import HTMLParser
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
    f"assets/{folder}{name}" for folder in ("", "en/") for name in ("demo.gif", "clean-dark.png", "phone-light.png", "tile-light.png")
}
SVG = "{http://www.w3.org/2000/svg}"


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _images(text: str) -> list[str]:
    """Fichiers du dépôt cités par leur adresse complète (HACS affiche le README hors de GitHub)."""
    return re.findall(rf"https://raw\.githubusercontent\.com/{REPOSITORY}/main/([^)\s\"]+)", text)


def _links(text: str) -> list[str]:
    """Cibles des liens, en Markdown et en HTML ; celles du dépôt, écrites en entier, ramenées à leur chemin."""
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'<a href="([^"]+)"', text)
    return [target.removeprefix(f"https://github.com/{REPOSITORY}/blob/main/").replace("&amp;", "&") for target in targets]


class _Tags(HTMLParser):
    """Balises d'une page, dans l'ordre, et celles mal fermées."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.names: list[str] = []
        self.images: list[dict[str, str | None]] = []
        self.opened: list[str] = []
        self.wrong: list[str] = []
        # Le code entre accents graves n'est pas du HTML.
        self.feed(re.sub(r"`[^`\n]*`", "", re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)))
        self.wrong += self.opened

    def handle_starttag(self, tag, attrs) -> None:
        self.names.append(tag)
        if tag == "img":
            self.images.append(dict(attrs))
        elif tag != "br":
            self.opened.append(tag)

    def handle_startendtag(self, tag, attrs) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag) -> None:
        if not self.opened or self.opened.pop() != tag:
            self.wrong.append(f"/{tag}")


def _headings(text: str) -> list[tuple[int, str]]:
    """Titres d'une page (niveau, texte), hors blocs de code."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    return [(len(level), title) for level, title in re.findall(r"^(#+) (.+?)\s*$", text, flags=re.M)]


def _anchors(name: str) -> set[str]:
    """Ancres que GitHub donne aux titres : minuscules, sans ponctuation, espaces en tirets."""
    seen: Counter[str] = Counter()
    anchors = set()
    for _, title in _headings(_read(name)):
        title = unescape(re.sub(r"<[^>]+>", "", title))
        slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        anchors.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
        seen[slug] += 1
    return anchors


@pytest.mark.parametrize("name", ["README.md", "README.fr.md"])
def test_readme_gives_the_minimum_home_assistant(name):
    minimum = json.loads(_read("hacs.json"))["homeassistant"].removesuffix(".0")
    assert set(re.findall(r"\b20\d\d\.\d+\b", _read(name))) == {minimum}


@pytest.mark.parametrize("name", ["README.md", "README.fr.md"])
def test_readme_layout(name):
    """Le README est surtout en HTML : une balise oubliée décale toute la suite de la page."""
    text = _read(name)
    tags = _Tags(text)
    assert not tags.wrong
    assert all(image.get("alt") for image in tags.images)
    # GitHub grise une ligne de tableau sur deux dans un même <tbody>.
    assert tags.names.count("tr") == tags.names.count("tbody")
    # HACS prend « #12 » pour un numéro de ticket, même dans un lien ; hors de GitHub, un lien relatif en HTML
    # ne mène nulle part.
    assert not re.search(r"#\d", text)
    assert not re.search(r'(?:href|src)="(?!https://)', text)
    # Sans ligne vide après du HTML, GitHub montre le Markdown tel quel (« - **… »).
    assert not re.search(r">\n(?:- |\*\*|\||#|!?\[)", text)
    # Parties cachées dans le Marketplace de Home Assistant : une marque de fin oubliée cacherait toute la suite.
    assert re.findall(r"<!-- ha-marketplace:exclude-(\w+) -->", text) == ["start", "end"] * 2


@pytest.mark.parametrize("name", FILES)
def test_images_and_links_exist(name):
    text = _read(name)
    missing = [path for path in _images(text) if not (ROOT / path).is_file()]
    for target in _links(text):
        if target.startswith(("https:", "http:", "mailto:")):
            continue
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


def test_both_readmes_have_the_same_layout_and_links():
    english, french = _read("README.md"), _read("README.fr.md")
    assert _Tags(english).names == _Tags(french).names
    # À la langue près : démo, pages du dépôt, images.
    def common(link: str) -> str:
        return link.replace("lang=fr", "lang=en").replace(".fr.md", ".md").replace(".com/fr/", ".com/").replace("assets/en/", "assets/")

    assert [common(link) for link in _links(english)] == [common(link) for link in _links(french)]


@pytest.mark.parametrize(("name", "lang", "other"), [("README.md", "en", "README.fr.md"), ("README.fr.md", "fr", "README.md")])
def test_readme_stays_in_its_language(name, lang, other):
    text = _read(name)
    links = _links(text)
    assert {found for link in links for found in re.findall(r"[?&]lang=(\w+)", link)} == {lang}
    pages = [link for link in links if link.endswith(".md")]
    assert pages.count(other) == 1
    assert {page.endswith(".fr.md") for page in pages if page != other} == {lang == "fr"}
    assert {image.startswith("assets/en/") for image in _images(text) if not image.startswith("assets/icons/")} == {lang == "en"}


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


@pytest.mark.parametrize("path", sorted((ROOT / "assets").glob("**/buttons/*.svg")) + sorted((ROOT / "assets/icons").glob("*.svg")), ids=lambda path: path.stem)
def test_icon_is_a_self_contained_image(path):
    text = path.read_text(encoding="utf-8")
    assert len(text) < 6_000
    root = ElementTree.fromstring(text)
    assert {element.tag.removeprefix(SVG) for element in root.iter()} <= {"svg", "rect", "path", "linearGradient", "stop"}
    assert set(re.findall(r"url\(([^)]*)\)", text)) <= {"#a"}
    assert "href" not in text
