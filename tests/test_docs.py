"""Documentation : elle suit le code (Home Assistant minimal, actions), ses images et ses liens existent, et
les deux langues ont les mêmes parties. Images dessinées (en-tête animé, boutons, icônes) : affichables par
GitHub."""

import json
import re
from collections import Counter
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
READMES = {"README.md": "en", "README.fr.md": "fr"}
# Images gardées sans être dans ces pages : l'aperçu du dépôt, envoyé à la main dans les réglages GitHub, et
# celles du README des versions déjà publiées, que HACS affiche tant qu'elles sont installées.
KEPT = {"assets/social-preview.png"} | {
    f"assets/{folder}{name}" for folder in ("", "en/") for name in ("demo.gif", "clean-dark.png", "phone-light.png", "tile-light.png")
}
SVG = "{http://www.w3.org/2000/svg}"
# Balises des images dessinées : ni script, ni police, ni lien.
DRAWN = set("svg title style defs g path rect circle ellipse polygon image mask clipPath linearGradient radialGradient stop".split())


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
    """Balises d'une page, dans l'ordre ; `wrong` : mal fermées, image sans texte ou lien sans adresse."""

    NEEDED = {"img": "alt", "a": "href"}

    def __init__(self, text: str) -> None:
        super().__init__()
        self.names: list[str] = []
        self.wrong: list[str] = []
        self.opened: list[tuple[str, str]] = []
        # Le code entre accents graves n'est pas du HTML ; ses retours à la ligne restent, pour les numéros.
        self.feed(re.sub(r"^```.*?^```|`[^`\n]*`", lambda code: "\n" * code[0].count("\n"), text, flags=re.M | re.S))
        self.wrong += [place for _, place in self.opened]

    def handle_starttag(self, tag, attrs) -> None:
        self.names.append(tag)
        place = f"<{tag}> ligne {self.getpos()[0]}"
        needed = self.NEEDED.get(tag)
        if needed and not dict(attrs).get(needed):
            self.wrong.append(f"{place} : {needed} manquant")
        if tag not in ("img", "br"):
            self.opened.append((tag, place))

    def handle_startendtag(self, tag, attrs) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag) -> None:
        if tag not in dict(self.opened):
            self.wrong.append(f"</{tag}> ligne {self.getpos()[0]}")
            return
        while (last := self.opened.pop())[0] != tag:
            self.wrong.append(last[1])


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


@pytest.mark.parametrize("name", [*READMES, "FEATURES.md", "FEATURES.fr.md"])
def test_minimum_home_assistant(name):
    minimum = json.loads(_read("hacs.json"))["homeassistant"].removesuffix(".0")
    text = _read(name)
    assert set(re.findall(r"\b20\d\d\.\d+\b", text)) == {minimum}
    assert name not in READMES or f"Home Assistant **{minimum}**" in text


@pytest.mark.parametrize("name", FILES)
def test_html_is_well_formed(name):
    """Une balise oubliée décale toute la suite ; un mot entre chevrons (« <nom> ») disparaît de la page."""
    assert not _Tags(_read(name)).wrong


@pytest.mark.parametrize("name", READMES)
def test_readme_layout(name):
    text = _read(name)
    tags = _Tags(text).names
    # GitHub grise une ligne de tableau sur deux dans un même <tbody>.
    assert tags.count("tr") == tags.count("tbody")
    # HACS prend « #12 » pour un numéro de ticket, même dans un lien, et ne complète pas les adresses en HTML.
    assert not re.findall(r".*#\d.*", text)
    assert not re.findall(r'(?:href|src)="(?!https://)[^"]*', text)
    # Collé à du HTML, sans ligne vide, le Markdown s'affiche tel quel (« **… »).
    markdown = re.compile(r"\*\*|\]\(|`|(?<!\w)\*\w|^(?:[-*+>|#]|\d+\.) ", flags=re.M)
    assert not [block for block in re.split(r"\n\s*\n", text) if block.startswith("<") and markdown.search(block)]


@pytest.mark.parametrize("name", READMES)
def test_readme_in_the_marketplace(name):
    """Le Marketplace de Home Assistant propose déjà l'installation : le README la lui fait sauter, et rien d'autre."""
    text = _read(name)
    shown = re.sub(r"<!-- ha-marketplace:exclude-start -->.*?<!-- ha-marketplace:exclude-end -->", "", text, flags=re.S)
    assert "ha-marketplace" not in shown
    assert "redirect/hacs_repository" not in shown
    titles = [title for _, title in _headings(shown)]
    assert [title for _, title in _headings(text) if not title.endswith("Installation")] == titles
    assert not _Tags(shown).wrong
    # Une ligne vide couperait le paragraphe des boutons.
    assert not re.findall(r"<p\b[^>]*>(?:(?!</p>).)*\n\s*\n", shown, flags=re.S)


@pytest.mark.parametrize("name", READMES)
def test_readme_names_the_right_part_of_the_guide(name):
    part = re.search(r"\((?:part|partie) (\d+) ", _read(name))[1]
    assert re.search(rf"^## {part}\. Actions ", _read(name.replace("README", "FEATURES")), flags=re.M)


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


@pytest.mark.parametrize(("name", "lang"), READMES.items())
def test_readme_stays_in_its_language(name, lang):
    text = _read(name)
    links = _links(text)
    # Sans langue dans l'adresse, la démo s'ouvre en français.
    assert not [link for link in links if "github.io/" in link and f"/?lang={lang}" not in link]
    assert {"/fr/" in link for link in links if "tasshack.com/" in link} == {lang == "fr"}
    (other,) = set(READMES) - {name}
    pages = [link for link in links if link.endswith(".md")]
    assert pages.count(other) == 1
    assert {page.endswith(".fr.md") for page in pages if page != other} == {lang == "fr"}
    assert {image.startswith("assets/en/") for image in _images(text) if not image.startswith("assets/icons/")} == {lang == "en"}


@pytest.mark.parametrize("name", ["FEATURES.md", "FEATURES.fr.md"])
def test_documented_actions_are_the_real_ones(name):
    # Décrites = inscrites : test_actions.py. « update » : caméras de carte, comme `homeassistant.update_entity`.
    actions = set(yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8"))) - {"update"}
    assert set(re.findall(r"`(?:dreame_control\.)?(vacuum_\w+)`", _read(name))) == actions


@pytest.mark.parametrize("name", ["FEATURES.md", "FEATURES.fr.md"])
def test_every_action_has_its_place_in_the_table(name):
    section = _read(name).split("\n## 16. ")[1].split("\n## ")[0]
    rows = [line.split("|")[2] for line in section.splitlines() if line.startswith("| ")][1:]
    listed = re.findall(r"`(\w+)`", " ".join(rows))
    assert Counter(listed) == Counter(yaml.safe_load((PACKAGE / "services.yaml").read_text(encoding="utf-8")).keys())


def _drawing(path: Path, largest: int) -> tuple[ElementTree.Element, Counter[str]]:
    """Image dessinée et ses balises. GitHub n'y accepte ni script, ni ressource extérieure ; elle est chargée à
    chaque visite du dépôt."""
    text = path.read_text(encoding="utf-8")
    assert len(text) < largest
    root = ElementTree.fromstring(text)
    assert root.tag == f"{SVG}svg"
    tags = Counter(element.tag.removeprefix(SVG) for element in root.iter())
    assert tags["path"]
    assert tags.keys() <= DRAWN
    assert not [key for element in root.iter() for key in element.attrib if key.startswith("on")]
    links = [value[:30] for element in root.iter() for key, value in element.attrib.items() if key.endswith("href")]
    assert len(links) == tags["image"]
    assert not [link for link in links if not link.startswith("data:image/webp;base64,")]
    assert not re.search(r"@import|@font-face", text)
    assert set(re.findall(r"url\(([^)]*)\)", text)) <= {f"#{element.get('id')}" for element in root.iter()}
    return root, tags


@pytest.mark.parametrize("name", ["header.svg", "en/header.svg"])
def test_header_is_a_self_contained_image(name):
    root, tags = _drawing(ROOT / "assets" / name, 600_000)
    assert tags["image"]
    style = root.find(f"{SVG}style").text
    # Chaque animation existe, et s'arrête si le système demande moins d'animations.
    assert set(re.findall(r"animation-name:(\w+)", style)) == set(re.findall(r"@keyframes (\w+)", style))
    assert "@media (prefers-reduced-motion:reduce){*{animation:none!important}" in style


@pytest.mark.parametrize("path", sorted((ROOT / "assets").glob("**/buttons/*.svg")) + sorted((ROOT / "assets/icons").glob("*.svg")), ids=lambda path: path.stem)
def test_icon_is_a_self_contained_image(path):
    _drawing(path, 6_000)
