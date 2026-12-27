"""Génère l'en-tête animé des README et l'aperçu du dépôt sur les réseaux (assets/).

    cd frontend && npm ci && npm run build && cd ..
    pip install pillow uharfbuzz
    python scripts/make_header.py            (--reuse : reprend les captures du passage précédent)

L'en-tête est un SVG animé en CSS, sans script ni ressource extérieure (GitHub n'en accepte pas) : captures
de la démo (logement fictif, frontend/demo/header/), robot et trajet dessinés par-dessus, textes convertis
en tracés (scripts/readme_header/). Les regarder avant de les commiter.
"""

import sys
from concurrent.futures import ProcessPoolExecutor

from readme_header.captures import Captures
from readme_header.layout import build
from readme_header.project import ASSETS, CACHE, ROOT, load_typeface, node
from readme_header.screens import Window
from readme_header.texts import TEXTS

HEADERS = {"fr": ASSETS / "header.svg", "en": ASSETS / "en" / "header.svg"}
# Aperçu fixe, en anglais, au format conseillé par GitHub (1280 × 640) : la carte en 3D.
PREVIEW, PREVIEW_HEIGHT, PREVIEW_SECOND = ASSETS / "social-preview.png", 640, 5.9


def assemble(lang: str, **options) -> str:
    window = Window(Captures(CACHE / "header" / lang))
    return build(window, load_typeface(), TEXTS[lang], **options)


def write_header(lang: str) -> str:
    svg = assemble(lang)
    HEADERS[lang].write_text(svg, encoding="utf-8", newline="\n")
    return f"{HEADERS[lang].relative_to(ROOT)} : {len(svg.encode()) / 1024:.0f} Ko"


def write_preview() -> str:
    source = CACHE / "header" / "preview.svg"
    source.write_text(assemble("en", height=PREVIEW_HEIGHT, corner=0), encoding="utf-8", newline="\n")
    node("demo/header/render.mjs", source, PREVIEW, PREVIEW_SECOND)
    return f"{PREVIEW.relative_to(ROOT)} : {PREVIEW.stat().st_size / 1024:.0f} Ko"


if __name__ == "__main__":
    if "--reuse" not in sys.argv[1:]:
        node("demo/header/capture.mjs", *HEADERS)
    with ProcessPoolExecutor() as pool:
        for job in [pool.submit(write_header, lang) for lang in HEADERS] + [pool.submit(write_preview)]:
            print(job.result())
