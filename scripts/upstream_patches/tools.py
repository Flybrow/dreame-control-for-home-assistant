"""Outils des transformations : chemins et remplacements vérifiés (échec si l'amont a changé)."""

from __future__ import annotations

import ast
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
# Fichiers et dossiers qui nous appartiennent : jamais écrasés par la synchro.
OWN = {"control", "config_flow.py", "manifest.json", "brand"}


def fail(msg: str) -> None:
    sys.exit(f"[sync] ERREUR : {msg}")


def replace_once(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        fail(f"motif introuvable ou ambigu dans {where} : {old[:60]!r}")
    return text.replace(old, new)


def regex_sub(text: str, pattern: str, repl: str, where: str, min_count: int = 1, *, exact: bool = False) -> str:
    """`exact` : ni plus ni moins de fois (un passage nouveau de l'amont est à lire avant d'être changé)."""
    new, count = re.subn(pattern, repl, text, flags=re.S)
    if count < min_count or (exact and count > min_count):
        fail(f"motif {pattern!r} trouvé {count} fois dans {where}, attendu {min_count}")
    return new


def drop(text: str, where: str, *names: str) -> str:
    """Retire des définitions entières, décorateurs compris : « NOM », « fonction », « Classe » ou
    « Classe.membre ». Par le nom et non par le texte : l'amont peut en changer le contenu."""
    lines = text.split("\n")
    module = ast.parse(text).body
    spans = []
    for name in names:
        owner, _, leaf = name.rpartition(".")
        body = [n for c in module if isinstance(c, ast.ClassDef) and c.name == owner for n in c.body] if owner else module
        found = [node for node in body if leaf in defined_names(node)]
        if len(found) != 1:
            fail(f"définition introuvable ou ambiguë dans {where} : {name}")
        start = min([found[0].lineno, *(d.lineno for d in getattr(found[0], "decorator_list", []))])
        spans.append((start - 1, found[0].end_lineno))
    for start, end in sorted(spans, reverse=True):
        while end < len(lines) - 1 and not lines[end].strip():
            end += 1
        del lines[start:end]
    return "\n".join(lines).rstrip("\n") + "\n"


def defined_names(node: ast.stmt) -> list[str]:
    """Nom défini par une instruction : fonction, classe ou constante."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
    return [t.id for t in targets if isinstance(t, ast.Name)]


def prune_import(text: str, module: str, where: str) -> str:
    """Bloc « from module import ( … ) » réduit aux noms qui servent encore dans le fichier."""
    match = re.search(rf"^from {re.escape(module)} import \(\n(.*?)^\)\n", text, re.S | re.M)
    if not match:
        fail(f"import de {module} introuvable dans {where}")
    rest = set(re.findall(r"\w+", text[: match.start()] + text[match.end() :]))
    kept = "".join(f"    {name},\n" for name in re.findall(r"\w+", match.group(1)) if name in rest)
    return f"{text[: match.start()]}from {module} import (\n{kept})\n{text[match.end() :]}"


def edit(path: Path, fn) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(fn(text), encoding="utf-8", newline="\n")
