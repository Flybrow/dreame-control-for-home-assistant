"""Accès aux appareils configurés (coordinateurs) et à leurs entités."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from typing import Any

from homeassistant.auth.models import User
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from ..const import DOMAIN


class DeviceNotFound(Exception):
    """Aucun appareil Dreame Control pour cet identifiant."""


def loaded_coordinators(hass: HomeAssistant) -> dict[str, Any]:
    """Coordinateurs des appareils chargés (pas ceux en échec ou en cours d'arrêt), dans l'ordre de la
    configuration : le « premier robot » (carte sans robot choisi) reste le même après un redémarrage."""
    return {entry.entry_id: entry.runtime_data for entry in hass.config_entries.async_loaded_entries(DOMAIN)}


def get_coordinator(hass: HomeAssistant, entry_id: str):
    coordinator = loaded_coordinators(hass).get(entry_id)
    if coordinator is None:
        raise DeviceNotFound(entry_id)
    return coordinator


def vacuum_entity_id(hass: HomeAssistant, entry_id: str) -> str | None:
    """Entité aspirateur d'un appareil (cible des actions de nettoyage)."""
    registry = er.async_get(hass)
    return next((e.entity_id for e in er.async_entries_for_config_entry(registry, entry_id) if e.domain == "vacuum"), None)


def may_read(hass: HomeAssistant, user: User, entry_id: str) -> bool:
    """L'utilisateur a-t-il le droit de voir ce robot ? Le même que pour son entité aspirateur : un
    compte limité à certaines entités ne voit ni la carte ni les nettoyages des autres robots."""
    if user.permissions.access_all_entities(POLICY_READ):
        return True
    entity_id = vacuum_entity_id(hass, entry_id)
    return entity_id is not None and user.permissions.check_entity(entity_id, POLICY_READ)


def readable_coordinator(hass: HomeAssistant, connection: ActiveConnection, entry_id: str):
    """`get_coordinator` d'une commande ouverte à tous : un robot que l'utilisateur n'a pas le droit
    de voir n'existe pas pour lui."""
    if not may_read(hass, connection.user, entry_id):
        raise DeviceNotFound(entry_id)
    return get_coordinator(hass, entry_id)


def selected_floor(device) -> int | None:
    """Étage sélectionné sur le robot (seul nettoyable) ; inconnu : None."""
    selected = getattr(getattr(device, "status", None), "selected_map", None)
    return getattr(selected, "map_id", None) if selected is not None else None


def on_floor(device, floor: int) -> bool:
    """Le robot est-il sur cet étage ? (Ailleurs, il nettoierait le même endroit d'une autre carte.)

    Étage inconnu : non s'il peut être sur un autre (nouvelle carte en attente de décision,
    plusieurs étages enregistrés) ; oui sinon : au démarrage de HA, la carte n'est pas encore
    reçue, et une programmation ne doit pas être refusée pour autant."""
    selected = selected_floor(device)
    if selected is not None:
        return selected == floor
    status = device.status
    if getattr(status, "has_temporary_map", False) or getattr(status, "has_new_map", False):
        return False
    return set(getattr(status, "map_data_list", None) or {}) <= {floor}


def floor_changing(device) -> bool:
    """La carte affichée n'est pas celle de l'étage sélectionné sur le robot : changement d'étage
    exécuté sans que sa réponse arrive, nouvelle carte pas encore reçue. Le robot appliquerait à
    l'autre étage ce qui est dessiné ici. Nouvelle carte en attente de décision : pas concernée."""
    shown = device.status.current_map
    saved = getattr(shown, "saved_map_id", None)
    selected = selected_floor(device)
    if not saved or selected is None or getattr(shown, "temporary_map", False):
        return False
    return bool(getattr(device.status, "multi_map", False)) and saved != selected


def shows_saved(device, lists: Iterable[str]) -> bool:
    """La carte en direct montre-t-elle ces listes (zones, murs, tapis…) de la carte enregistrée ?

    Non au début d'un nettoyage, tant que le robot ne s'est pas situé (saved_map_status ≠ 2) : la
    carte affichée est provisoire. Chaque liste étant remplacée en entier, une zone ajoutée à ce
    moment-là effacerait toutes les autres."""
    status = device.status
    shown = status.current_map
    saved = (getattr(status, "map_data_list", None) or {}).get(getattr(shown, "saved_map_id", None))
    if saved is None or getattr(shown, "temporary_map", False) or getattr(shown, "saved_map_status", 2) == 2:
        return True
    # Robot sans télémètre, à sa base : le pilote affiche la carte enregistrée (get_map_for_render).
    if not getattr(device.capability, "lidar_navigation", True) and getattr(status, "docked", False) and not status.started:
        return True
    return not any(getattr(saved, name, None) and not getattr(shown, name, None) for name in lists)


def floor_id(map_data, device=None) -> int | None:
    """Étage d'une carte : identifiant de la carte ENREGISTRÉE.

    La carte en direct a son propre map_id (ex. 17) ; saved_map_id (ex. 3) est celui de la
    carte enregistrée, le même que l'attribut selected_map_id de l'aspirateur et que les clés
    de map_data_list attendues par les commandes de carte (fusion, division, sauvegarde…).
    Sans saved_map_id : la carte sélectionnée du robot (`device`), jamais l'identifiant en
    direct, que les commandes de carte refusent (« carte introuvable »).
    """
    if map_data is None:
        return None
    saved = getattr(map_data, "saved_map_id", None)
    if saved:
        return saved
    selected = getattr(getattr(device, "status", None), "selected_map", None) if device is not None else None
    if selected is not None and getattr(selected, "map_id", None):
        return selected.map_id
    return map_data.map_id


def floor_key(map_data) -> int | None:
    """Clé d'étage telle que l'interface l'envoie et que `same_floor` l'accepte :
    saved_map_id, ou l'identifiant en direct pour une carte temporaire (pas encore
    enregistrée). À noter dans les instantanés et à revérifier après une attente."""
    if map_data is None:
        return None
    return getattr(map_data, "saved_map_id", None) or map_data.map_id


def same_floor(map_data, map_id: int | None, device=None, legacy: bool = False) -> bool:
    """`map_id` désigne-t-il l'étage de `map_data` ?

    `legacy=True` (anciens instantanés et anciennes sauvegardes, qui notaient l'identifiant
    de la carte en direct) : cet identifiant est aussi accepté. Jamais pour une nouvelle
    requête : l'identifiant en direct d'un étage peut valoir l'identifiant enregistré d'un autre.
    Carte sans saved_map_id (temporaire) : son identifiant en direct est accepté, comme
    l'interface l'envoie. Sans identifiant ou sans carte, rien à comparer.
    """
    if map_id is None or map_data is None:
        return True
    # Carte sans identifiant enregistré (carte temporaire après une cartographie) :
    # l'interface la désigne par son identifiant en direct (saved_map_id || map_id), et
    # seulement par lui — pas par l'étage sélectionné avant la cartographie.
    if not getattr(map_data, "saved_map_id", None):
        return map_id == map_data.map_id
    if map_id == floor_id(map_data, device):
        return True
    return legacy and map_id == map_data.map_id


def entities_of(hass: HomeAssistant, entry_id: str, mac: str) -> dict[str, dict[str, str]]:
    """Entités d'un appareil par plateforme, classées par clé (unique_id sans le préfixe MAC)."""
    registry = er.async_get(hass)
    prefix = f"{mac}_"
    entities: dict[str, dict[str, str]] = {}
    for item in er.async_entries_for_config_entry(registry, entry_id):
        key = item.unique_id[len(prefix):] if item.unique_id.startswith(prefix) else item.unique_id
        entities.setdefault(item.domain, {})[key] = item.entity_id
    return entities


def describe_devices(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Liste des appareils avec leurs entités, classées par clé (suffixe de unique_id)."""
    result = []
    for entry_id, coordinator in loaded_coordinators(hass).items():
        device = coordinator.device
        entities = entities_of(hass, entry_id, device.mac)
        entry = hass.config_entries.async_get_entry(entry_id)
        result.append(
            {
                "entry_id": entry_id,
                "name": entry.title if entry else device.name,
                "model": getattr(device.info, "model", None) if device.info else None,
                "firmware": getattr(device.info, "firmware_version", None) if device.info else None,
                # Nom de l'appareil dans HA (celui choisi par l'utilisateur s'il l'a renommé) : les
                # noms des entités commencent par lui, l'interface le retire de leurs libellés.
                "device_name": device_display_name(hass, entry_id, device.mac),
                "entities": entities,
                # Appareils du même robot (Dreame Control et, le cas échéant, Dreame Vacuum) :
                # sert à retrouver toutes les automatisations qui le concernent.
                "device_ids": known_device_ids(robot_devices(hass, entry_id, device.mac)),
                "capabilities": _capabilities(device),
                # Identifiant stable du robot (survit à une réinstallation de l'intégration,
                # contrairement à entry_id) sans exposer son adresse MAC : sert aux
                # fichiers de sauvegarde. Salé avec l'identifiant de cette instance de HA.
                "robot_id": robot_id(device.mac, hass.data.get(DATA_ROBOT_SALT, "")),
            }
        )
    return result


# Sel de robot_id : identifiant de l'instance de HA (helpers.instance_id), lu à la mise en place.
DATA_ROBOT_SALT = f"{DOMAIN}_robot_salt"


def robot_id(mac: str | None, salt: str = "") -> str | None:
    """Empreinte stable de l'adresse MAC (16 caractères hexadécimaux).

    Salée avec l'identifiant de l'instance de HA : une MAC a peu de valeurs possibles une
    fois le préfixe du fabricant connu, une empreinte sans sel se retrouverait par essais.
    Sans le sel (propre à cette installation de HA), l'empreinte ne permet pas de la retrouver.
    Stable tant que HA n'est pas réinstallé (réinstaller l'intégration ne la change pas).
    """
    if not mac:
        return None
    return hashlib.sha256(f"{salt}:{mac.lower()}".encode()).hexdigest()[:16]


def device_display_name(hass: HomeAssistant, entry_id: str, mac: str) -> str | None:
    """Nom affiché de l'appareil du robot dans HA (renommé par l'utilisateur, sinon d'origine)."""
    items = dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
    item = next((d for d in items if (DOMAIN, mac) in d.identifiers), None)
    return (item.name_by_user or item.name) if item else None


def robot_devices(hass: HomeAssistant, entry_id: str, mac: str) -> list[dr.DeviceEntry]:
    """Appareils du robot : celui de Dreame Control et, avant la bascule, celui de Dreame Vacuum."""
    devices = dr.async_get(hass)
    entry_ids = [entry_id] + [
        e.entry_id for e in hass.config_entries.async_entries("dreame_vacuum") if (e.unique_id or "").lower() == mac.lower()
    ]
    return [d for eid in entry_ids for d in dr.async_entries_for_config_entry(devices, eid)]


def known_device_ids(devices: Iterable[dr.DeviceEntry]) -> list[str]:
    """Identifiants sous lesquels une automatisation peut citer ces appareils : l'actuel, et celui
    d'avant Home Assistant 2026.8 quand une autre intégration (un routeur…) partageait l'appareil.
    Il a été coupé en un par intégration ; les automatisations d'alors gardent l'ancien identifiant,
    que les actions de HA et sa recherche « éléments liés » suivent encore."""
    devices = list(devices)
    former = [d.composite_device_id for d in devices if getattr(d, "composite_device_id", None)]
    return list(dict.fromkeys([*(d.id for d in devices), *former]))


# Capacités utiles à l'interface (fonctions affichées seulement si le robot les gère).
CAPABILITIES = (
    "floor_material",
    "floor_direction_cleaning",
    "segment_visibility",
    "wifi_map",
    "ai_detection",
    "carpet_type",
    "floor_mats",
    "carpet_recognition",
)


def _capabilities(device) -> dict[str, bool]:
    cap = device.capability
    return {name: bool(getattr(cap, name, False)) for name in CAPABILITIES}
