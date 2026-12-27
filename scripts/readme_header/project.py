"""Dossiers, Node.js et police : ce que partagent make_header.py et make_readme_icons.py."""

import shutil
import subprocess
from pathlib import Path

from .outlines import Typeface

ROOT = Path(__file__).resolve().parent.parent.parent
ASSETS = ROOT / "assets"
FRONTEND = ROOT / "frontend"
CACHE = FRONTEND / ".cache"


def node(*arguments: object) -> None:
    """Lance Node.js depuis frontend/."""
    program = shutil.which("node")
    if not program:
        raise SystemExit("Node.js introuvable.")
    subprocess.run([program, *map(str, arguments)], cwd=FRONTEND, check=True)


def download_typeface() -> None:
    """Télécharge la police des textes si elle n'est pas déjà dans le cache (les captures le font aussi)."""
    node("--input-type=module", "-e", 'import { font } from "./demo/fonts.mjs"; await font("inter");')


def load_typeface() -> Typeface:
    return Typeface(CACHE / "fonts" / "inter.ttf")
