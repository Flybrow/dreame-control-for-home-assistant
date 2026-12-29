"""Traductions amont : chaînes de la Dreame Vacuum Card et textes sans usage retirés, les nôtres ajoutées."""

from __future__ import annotations

import json
import re

from .tools import DOMAIN, OVERLAY, OWN, UPSTREAM_DOMAIN, WORK, fail

# Titres de la Dreame Vacuum Card dont le pilote se sert aussi : pièce sans nom (« Pièce 3 »),
# ronde de l'historique. Sans eux, ces noms restent en anglais dans toutes les langues.
DRIVER_TITLES = {"segment_name_placeholder", "segment_unavailable", "cruising"}

# Étage sans nom : « Map 1 » est un choix de l'entité « Étage sélectionné », que des
# automatisations nomment ; le traduire les casserait.
KEPT_IN_ENGLISH = {"map_name_placeholder"}

# Motif d'interruption d'un nettoyage : le pilote n'en fait pas un capteur, l'historique de l'interface le lit.
READ_BY_THE_INTERFACE = {"task_interrupt_reason"}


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
        kept = {k: strip(v) for k, v in node.items() if k not in ("dvc", "dvc_key", "invalid_key")}
        return {k: v for k, v in kept.items() if v != {}}

    out = strip(data)
    components = out["entity_component"]
    titles = components["frontend_title"]["state"]
    out["entity_component"] = {
        "frontend_title": {"state": {k: v for k, v in titles.items() if k in DRIVER_TITLES}},
        **{k: v for k, v in components.items() if not k.startswith("frontend_")},
    }
    return out


def put_where_asked(data: dict) -> None:
    """Textes rangés sous un autre nom que celui que l'entité demande : ils ne s'affichaient pas."""
    entities = data["entity"]
    # Aspiration et statut de l'aspirateur : demandés sous le nom de l'intégration, qui a changé. Ses
    # états gardent les mots de Home Assistant, les mêmes que pour les autres aspirateurs.
    vacuum = entities["vacuum"].pop(UPSTREAM_DOMAIN)
    del vacuum["state"]
    entities["vacuum"][DOMAIN] = vacuum
    # Capteur renommé par l'amont sans son texte.
    entities["sensor"]["dirty_water_channel_dirty_left"] = entities["sensor"].pop("dirty_water_channel_left")


def named_by_the_driver() -> set[str]:
    """Mots dont le pilote peut faire le nom d'un texte : entre guillemets, ou propriété, action et état
    du robot (en majuscules)."""
    words = set()
    for path in WORK.rglob("*.py"):
        if path.name != "resources.py" and path.relative_to(WORK).parts[0] not in OWN:
            code = path.read_text(encoding="utf-8")
            words |= set(re.findall(r"[\"'](\w+)[\"']", code))
            words |= {name.lower() for name in re.findall(r"\b[A-Z][A-Z0-9_]*\b", code)}
    return words


def strip_unused(data: dict, named: set[str]) -> None:
    """Retire les textes que rien ne demande : la carte payante rangeait une partie des siens parmi ceux
    des entités."""
    entities = data["entity"]
    for platform in list(entities):
        if not (WORK / f"{platform}.py").exists():
            del entities[platform]
    # « …_low » : variante du message d'entretien (« bientôt à remplacer »).
    texts = [*entities.values(), data["entity_component"]["notification"]["state"], data["options"].get("error", {})]
    for part in texts:
        for key in [key for key in part if key.removesuffix("_low") not in named]:
            del part[key]
    if not data["options"].get("error"):
        data["options"].pop("error", None)


def deep_merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def patch_translations() -> None:
    check_driver_titles()
    named = named_by_the_driver() | READ_BY_THE_INTERFACE
    for path in (WORK / "translations").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        data = strip_dvc_strings(data)
        text = json.dumps(data, ensure_ascii=False, indent=2).replace("Dreame Vacuum", "Dreame Control")
        data = json.loads(text)
        put_where_asked(data)
        strip_unused(data, named)
        overlay = OVERLAY / "translations" / path.name
        if not overlay.exists():
            overlay = OVERLAY / "translations" / "en.json"
        deep_merge(data, json.loads(overlay.read_text(encoding="utf-8")))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
