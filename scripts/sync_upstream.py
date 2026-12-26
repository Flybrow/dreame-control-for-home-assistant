"""Synchronise le backend Tasshack/dreame-vacuum (MIT) dans custom_components/dreame_control.

Usage : python scripts/sync_upstream.py [tag]   (défaut : contenu de upstream/VERSION)

Copie l'intégration amont, retire la Dreame Vacuum Card (sous licence séparée),
renomme le domaine et branche notre paquet `control`. Chaque transformation
(upstream_patches/, un module par sujet) vérifie que son motif existe : si
l'amont change, le script échoue au lieu de produire une intégration cassée.

Atomique : tout est préparé dans une copie (dossier voisin) ; le dossier de
l'intégration n'est remplacé qu'à la fin, si chaque étape a réussi.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from upstream_patches.cloud import patch_protocol
from upstream_patches.coordinator import patch_coordinator
from upstream_patches.device import patch_device
from upstream_patches.flow import write_flow_base
from upstream_patches.map import patch_map
from upstream_patches.platforms import (
    patch_button,
    patch_camera,
    patch_const,
    patch_entity,
    patch_init,
    patch_select,
    patch_sensor,
    patch_services,
    patch_vacuum,
)
from upstream_patches.texts import patch_translations
from upstream_patches.tools import DEST, DOMAIN, ROOT, ROOT_URL, UPSTREAM_DOMAIN, WORK, fail

VERSION_FILE = ROOT / "upstream" / "VERSION"
# Commit amont du tag synchronisé : un tag déplacé en amont est détecté.
COMMIT_FILE = ROOT / "upstream" / "COMMIT"
UPSTREAM_REPO = "https://github.com/Tasshack/dreame-vacuum.git"
# Ancienne version, gardée le temps de l'échange.
OLD = DEST.parent / f".{DOMAIN}.old"

# Contenu attendu de l'intégration amont, et de son pilote (dossier « dreame »). Un ajout ou un retrait amont
# (par exemple de nouvelles ressources de la carte payante) arrête la synchro : à examiner
# avant de l'accepter ici.
EXPECTED_UPSTREAM = {
    "__init__.py", "binary_sensor.py", "button.py", "camera.py", "config_flow.py", "const.py",
    "coordinator.py", "diagnostics.py", "dreame", "entity.py", "frontend.py", "manifest.json",
    "number.py", "recorder.py", "select.py", "sensor.py", "services.yaml", "strings.json",
    "switch.py", "time.py", "translations", "vacuum.py",
}
EXPECTED_DRIVER = {
    "__init__.py", "const.py", "device.py", "exceptions.py", "map.py", "protocol.py", "resources.py", "types.py",
}

# Fichiers et dossiers qui nous appartiennent : jamais écrasés par la synchro.
OWN = {"control", "config_flow.py", "manifest.json", "brand"}
# Dépendances facultatives propres à Dreame Control (gardées quoi que dise l'amont).
OWN_AFTER_DEPENDENCIES = {"conversation", "lovelace"}


def clone(tag: str, into: Path) -> Path:
    result = subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", tag, UPSTREAM_REPO, str(into)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        fail(f"git clone {tag} a échoué :\n{result.stderr.strip()}")
    return into / "custom_components" / UPSTREAM_DOMAIN


def check_commit(tag: str, repo: Path) -> str:
    """SHA du commit cloné ; refus si le tag déjà synchronisé pointe ailleurs qu'avant."""
    result = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    if result.returncode != 0:
        fail(f"commit amont illisible :\n{result.stderr.strip()}")
    sha = result.stdout.strip()
    known_tag = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else None
    known_sha = COMMIT_FILE.read_text(encoding="utf-8").strip() if COMMIT_FILE.exists() else None
    if known_tag == tag and known_sha and known_sha != sha:
        fail(
            f"le tag {tag} pointe maintenant sur {sha} au lieu de {known_sha} : vérifier l'amont, "
            f"puis supprimer {COMMIT_FILE.relative_to(ROOT)} pour accepter ce commit"
        )
    return sha


# Fichiers texte : fins de ligne normalisées en LF (certains fichiers amont sont en CRLF ;
# sans cela, le résultat dépendrait du système et le contrôle CI de la synchro échouerait).
TEXT_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".md", ".txt"}


CRLF = bytes((13, 10))
LF = bytes((10,))


def lf(data: bytes) -> bytes:
    return data.replace(CRLF, LF)


def normalize_line_endings(root: Path) -> None:
    for path in root.rglob("*"):
        if path.is_file() and (path.suffix in TEXT_SUFFIXES or path.name.startswith("LICENSE")):
            data = path.read_bytes()
            if CRLF in data:
                path.write_bytes(lf(data))


def copy_upstream(src: Path) -> dict:
    for folder, expected in ((src, EXPECTED_UPSTREAM), (src / "dreame", EXPECTED_DRIVER)):
        found = {item.name for item in folder.iterdir() if item.name != "__pycache__"}
        if found != expected:
            fail(
                f"contenu amont inattendu ({folder.name}) : ajoutés "
                f"{sorted(found - expected)}, retirés {sorted(expected - found)}"
            )
    for item in WORK.iterdir():
        if item.name in OWN:
            continue
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    for item in src.iterdir():
        if item.name in OWN and item.name != "manifest.json":
            continue
        if item.name in ("frontend.py", "manifest.json", "strings.json", "__pycache__"):
            continue
        target = WORK / item.name
        shutil.copytree(item, target) if item.is_dir() else shutil.copy2(item, target)
    normalize_line_endings(WORK)
    return json.loads((src / "manifest.json").read_text(encoding="utf-8"))


def write_manifest(upstream: dict, tag: str) -> None:
    path = WORK / "manifest.json"
    current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    manifest = {
        "domain": DOMAIN,
        "name": "Dreame Control",
        "after_dependencies": sorted(set(upstream.get("after_dependencies", [])) | OWN_AFTER_DEPENDENCIES),
        "codeowners": ["@Flybrow"],
        "config_flow": True,
        # image_upload : images de fond de la carte (control/local_map.py).
        "dependencies": sorted(set(upstream.get("dependencies", [])) | {"frontend", "http", "image_upload", "panel_custom", "websocket_api"}),
        "documentation": ROOT_URL,
        "iot_class": upstream.get("iot_class", "cloud_polling"),
        "issue_tracker": f"{ROOT_URL}/issues",
        "requirements": upstream.get("requirements", []),
        "version": current.get("version", "0.1.0"),
    }
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[sync] manifest : backend amont {tag}, version {manifest['version']}")


def remove(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)


def swap() -> None:
    """Remplace l'intégration par la copie de travail (ancienne version rétablie en cas d'échec)."""
    remove(OLD)
    DEST.rename(OLD)
    try:
        WORK.rename(DEST)
    except OSError:
        OLD.rename(DEST)
        raise
    remove(OLD)


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else VERSION_FILE.read_text(encoding="utf-8").strip()
    DEST.mkdir(parents=True, exist_ok=True)
    remove(WORK)
    shutil.copytree(DEST, WORK, ignore=shutil.ignore_patterns("__pycache__"))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = clone(tag, Path(tmp) / "upstream")
            sha = check_commit(tag, Path(tmp) / "upstream")
            upstream_manifest = copy_upstream(src)
            write_flow_base(src)
            license_text = lf((Path(tmp) / "upstream" / "LICENSE").read_bytes())
        patch_const()
        patch_camera()
        patch_init()
        patch_services()
        patch_button()
        patch_select()
        patch_sensor()
        patch_vacuum()
        patch_coordinator()
        patch_entity()
        patch_protocol()
        patch_map()
        patch_device()
        patch_translations()
        write_manifest(upstream_manifest, tag)
        # Avis de licence dans le paquet installé (HACS n'installe que ce dossier).
        # Fins de ligne LF : résultat identique quel que soit le système qui synchronise.
        for name in ("LICENSE", "THIRD_PARTY_NOTICES"):
            (WORK / name).write_bytes(lf((ROOT / name).read_bytes()))
        (WORK / "LICENSE.upstream").write_bytes(license_text)
        swap()
    finally:
        remove(WORK)
    (ROOT / "upstream" / "LICENSE").write_bytes(license_text)
    VERSION_FILE.write_text(tag + "\n", encoding="utf-8", newline="\n")
    COMMIT_FILE.write_text(sha + "\n", encoding="utf-8", newline="\n")
    print(f"[sync] OK : backend {tag} ({sha[:12]}) synchronisé")


if __name__ == "__main__":
    main()
