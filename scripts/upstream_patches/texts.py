"""Traductions amont : chaînes de la Dreame Vacuum Card retirées, les nôtres ajoutées."""

from __future__ import annotations

import json
import re

from .tools import OVERLAY, WORK, fail

# Titres de la Dreame Vacuum Card dont le pilote se sert aussi : pièce sans nom (« Pièce 3 »),
# ronde de l'historique. Sans eux, ces noms restent en anglais dans toutes les langues.
DRIVER_TITLES = {"segment_name_placeholder", "segment_unavailable", "cruising"}

# Étage sans nom : « Map 1 » est un choix de l'entité « Étage sélectionné », que des
# automatisations nomment ; le traduire les casserait.
KEPT_IN_ENGLISH = {"map_name_placeholder"}


def check_driver_titles() -> None:
    """Le pilote n'utilise pas d'autre titre que ceux-là (sinon : échec explicite)."""
    used = set()
    for path in WORK.glob("*.py"):
        used |= set(re.findall(r'_localize_entity_component\(\s*"(\w+)"', path.read_text(encoding="utf-8")))
    if used != DRIVER_TITLES | KEPT_IN_ENGLISH:
        fail(f"titres traduits utilisés par le pilote : {sorted(used)}")


def strip_dvc_strings(data: dict) -> dict:
    """Retire les chaînes propres à la Dreame Vacuum Card (sauf DRIVER_TITLES)."""

    def strip(node):
        if not isinstance(node, dict):
            return node
        return {k: strip(v) for k, v in node.items() if k not in ("dvc", "dvc_key")}

    out = strip(data)
    components = out["entity_component"]
    titles = components["frontend_title"]["state"]
    out["entity_component"] = {
        "frontend_title": {"state": {k: v for k, v in titles.items() if k in DRIVER_TITLES}},
        **{k: v for k, v in components.items() if not k.startswith("frontend_")},
    }
    return out


def deep_merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def patch_translations() -> None:
    check_driver_titles()
    for path in (WORK / "translations").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        data = strip_dvc_strings(data)
        text = json.dumps(data, ensure_ascii=False, indent=2).replace("Dreame Vacuum", "Dreame Control")
        data = json.loads(text)
        overlay = OVERLAY / "translations" / path.name
        if not overlay.exists():
            overlay = OVERLAY / "translations" / "en.json"
        deep_merge(data, json.loads(overlay.read_text(encoding="utf-8")))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
