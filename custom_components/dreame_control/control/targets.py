"""Ce que vise une action de Home Assistant : appel d'action, ou action d'une automatisation."""

from __future__ import annotations

from collections.abc import Collection
from typing import Any

from homeassistant.const import ATTR_AREA_ID, ATTR_DEVICE_ID, ATTR_ENTITY_ID, ATTR_FLOOR_ID, ATTR_LABEL_ID, ENTITY_MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids

TARGET_KEYS = (ATTR_ENTITY_ID, ATTR_DEVICE_ID, ATTR_AREA_ID, ATTR_FLOOR_ID, ATTR_LABEL_ID)


def _ids(value: Any) -> list[str]:
    """Identifiants d'une cible : un seul, une liste, ou un texte séparé par des virgules."""
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    return [str(v) for v in value] if isinstance(value, (list, tuple, set)) else []


def aims_at(hass: HomeAssistant, data: dict[str, Any], entities: Collection[str]) -> bool:
    """La cible vise-t-elle l'une de ces entités ? Par elle-même, son appareil, sa pièce, son
    étage ou une étiquette : mêmes règles que les actions de HA."""
    target = {key: _ids(data.get(key)) for key in TARGET_KEYS}
    if ENTITY_MATCH_ALL in target[ATTR_ENTITY_ID]:
        return bool(entities)
    selected = async_extract_referenced_entity_ids(hass, TargetSelection(target))
    return not (selected.referenced | selected.indirectly_referenced).isdisjoint(entities)


def action_aims_at(hass: HomeAssistant, action: dict[str, Any], entities: Collection[str]) -> bool:
    """Comme `aims_at`, pour une action écrite dans une automatisation. Cible absente ou calculée
    (modèle) : on ne peut pas savoir, la réponse est oui."""
    data: dict[str, Any] = {}
    for part in (action, action.get("data"), action.get("target")):
        if isinstance(part, str):
            return True
        if isinstance(part, dict):
            data.update({key: part[key] for key in TARGET_KEYS if part.get(key)})
    if not data or any("{" in value for ids in data.values() for value in _ids(ids)):
        return True
    # Action « d'appareil » de HA : son entité est désignée par son identifiant du registre.
    registry = er.async_get(hass)
    data[ATTR_ENTITY_ID] = [er.async_resolve_entity_id(registry, e) or e for e in _ids(data.get(ATTR_ENTITY_ID))]
    return aims_at(hass, data, entities)
