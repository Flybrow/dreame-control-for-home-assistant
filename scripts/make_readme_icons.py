"""Génère les boutons et les icônes des README (assets/), dans le style de l'en-tête animé.

    cd frontend && npm ci && cd ..
    pip install uharfbuzz
    python scripts/make_readme_icons.py

Dessins : Material Design Icons (paquet @mdi/js). Textes : police Inter, convertis en tracés comme ceux de
l'en-tête. Les regarder avant de les commiter.
"""

import re

from readme_header.outlines import Style, Typeface
from readme_header.project import ASSETS, FRONTEND, download_typeface, load_typeface
from readme_header.svg import num

BLUE, LIGHT, WHITE = "#03a9f4", "#4fc3f7", "#fff"

# Boutons sous l'en-tête : dessin, texte dans chaque langue. Le premier est le principal.
BUTTONS = {
    "demo": ("mdiPlay", {"fr": "Essayer la démo", "en": "Try the live demo"}),
    "install": ("mdiDownload", {"fr": "Installer", "en": "Install"}),
    "features": ("mdiViewGrid", {"fr": "Toutes les fonctions", "en": "All features"}),
    "language": ("mdiTranslate", {"fr": "English", "en": "Français"}),
}
FOLDERS = {"fr": ASSETS / "buttons", "en": ASSETS / "en" / "buttons"}
# Icônes des titres.
TITLES = {
    "live": "mdiMapMarkerPath",
    "clean": "mdiBroom",
    "editor": "mdiVectorSquareEdit",
    "schedules": "mdiCalendarClock",
    "care": "mdiWrench",
    "history": "mdiHistory",
    "voice": "mdiMicrophoneMessage",
    "screens": "mdiMonitorCellphone",
    "install": "mdiDownload",
    "robots": "mdiRobotVacuum",
    "more": "mdiInformationOutline",
}
# Chiffre ou initiale en tête des lignes de tableau.
ROWS = {"step-1": "1", "step-2": "2", "step-3": "3", "dreame": "D", "mova": "M", "trouver": "T", "xiaomi": "X"}

# Tuile de 36 dans une image de 42 : l'écart avec le texte est dans l'image, pour qu'un titre qui passe à la
# ligne reparte du bord gauche. GitHub centre l'image à mi-hauteur des minuscules : la marge du bas remonte la
# tuile à mi-hauteur des majuscules. Les lignes de tableau ont une marge de plus, en haut et en bas.
TILE, WIDTH = 36, 42
TITLE_MARGINS, ROW_MARGINS = (0, 5), (6, 8)


def svg(width: float, height: float, left: float, top: float, content: str) -> str:
    size = f'width="{num(width)}" height="{num(height)}" viewBox="{num(left)} {num(top)} {num(width)} {num(height)}"'
    return f'<svg xmlns="http://www.w3.org/2000/svg" {size}>{content}</svg>\n'


def symbol(icon: str, x: float, y: float, size: float, fill: str) -> str:
    """Dessin Material Design Icons, dans un carré de côté `size` (24 à l'origine)."""
    return f'<path transform="translate({num(x)} {num(y)})scale({num(size / 24, 4)})" fill="{fill}" d="{icon}"/>'


def button(typeface: Typeface, icon: str, text: str, primary: bool) -> str:
    """Bouton en pilule, avec 4 pixels transparents de chaque côté : l'écart entre deux boutons."""
    label = typeface.outline(text, Style(15, 620, -0.005))
    width, height = label.width + 58, 42
    outline = f'<rect x=".75" y=".75" width="{num(width - 1.5)}" height="{num(height - 1.5)}" rx="{num(height / 2 - .75)}"'
    shape = (
        f'<rect width="{num(width)}" height="{height}" rx="{num(height / 2)}" fill="{BLUE}"/>'
        if primary
        else f'{outline} fill="#101c23" stroke="#2f7ea1" stroke-width="1.5"/>'
    )
    content = symbol(icon, 17, 11, 20, WHITE if primary else LIGHT) + label.at(43, 26.5, WHITE if primary else "#e8f4fb")
    return svg(width + 8, height, -4, 0, shape + content)


def tile(content: str, margins: tuple[int, int]) -> str:
    above, below = margins
    shape = (
        '<linearGradient id="a" x2="1" y2="1"><stop stop-color="#0f2c3c"/><stop offset="1" stop-color="#0d3f58"/>'
        f'</linearGradient><rect width="{TILE}" height="{TILE}" rx="10" fill="url(#a)"/>'
    )
    return svg(WIDTH, above + TILE + below, 0, -above, shape + content)


def main() -> None:
    download_typeface()
    typeface = load_typeface()
    icons = dict(re.findall(r'\b(mdi\w+) = "([^"]+)"', (FRONTEND / "node_modules/@mdi/js/mdi.js").read_text(encoding="utf-8")))
    images = {
        folder / f"{name}.svg": button(typeface, icons[icon], texts[lang], primary=name == "demo")
        for lang, folder in FOLDERS.items()
        for name, (icon, texts) in BUTTONS.items()
    }
    images |= {
        ASSETS / "icons" / f"{name}.svg": tile(symbol(icons[icon], 7, 7, 22, LIGHT), TITLE_MARGINS) for name, icon in TITLES.items()
    }
    middle, style = TILE / 2, Style(20, 750)
    images |= {
        ASSETS / "icons" / f"{name}.svg": tile(typeface.centred(character, style, middle, middle, LIGHT), ROW_MARGINS)
        for name, character in ROWS.items()
    }
    for path, image in images.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(image, encoding="utf-8", newline="\n")
    print(f"{len(images)} images, {sum(len(image) for image in images.values()) / 1024:.0f} Ko")


if __name__ == "__main__":
    main()
