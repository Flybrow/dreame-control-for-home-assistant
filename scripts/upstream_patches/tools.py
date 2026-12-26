"""Outils des transformations : chemins et remplacements vérifiés (échec si l'amont a changé)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DEST = ROOT / "custom_components" / "dreame_control"
OVERLAY = ROOT / "overlay"
UPSTREAM_DOMAIN = "dreame_vacuum"
DOMAIN = "dreame_control"
ROOT_URL = "https://github.com/Flybrow/dreame-control-for-home-assistant"
# Copie de travail : elle remplace l'intégration à la fin.
WORK = DEST.parent / f".{DOMAIN}.sync"


def fail(msg: str) -> None:
    sys.exit(f"[sync] ERREUR : {msg}")


def replace_once(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        fail(f"motif introuvable ou ambigu dans {where} : {old[:60]!r}")
    return text.replace(old, new)


def regex_sub(text: str, pattern: str, repl: str, where: str, min_count: int = 1) -> str:
    new, count = re.subn(pattern, repl, text, flags=re.S)
    if count < min_count:
        fail(f"motif {pattern!r} absent de {where}")
    return new


def edit(path: Path, fn) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(fn(text), encoding="utf-8", newline="\n")
