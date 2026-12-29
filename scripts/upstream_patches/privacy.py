"""Données privées : ce que l'intégration montre, enregistre dans l'historique de HA, écrit dans le
journal ou met dans ses diagnostics (joints à des rapports publics)."""

from __future__ import annotations

from .tools import WORK, drop, edit, prune_import, replace_once


def wifi_access_point(t: str) -> str:
    """Attribut `ap` : sans l'identifiant de la borne Wi-Fi (BSSID), qui situe le logement dans les
    bases publiques de points d'accès. L'interface montre le nom, le signal et l'adresse IP.
    Et sans `__repr__`, faux (il échouait) et jamais appelé."""
    t = replace_once(t, '                "bssid": ap.get("bssid"),\n', "", "dreame/device.py")
    return drop(t, "dreame/device.py", "DreameVacuumDeviceInfo.__repr__")


def backup_without_its_file(t: str) -> str:
    """Attribut `recovery_map_list` des caméras, lisible par tous : sans le nom du fichier du cloud, qui
    porte les identifiants du compte et du robot."""
    return replace_once(
        t,
        '                "map_type": self.map_type.name.replace("_", " ").title(),\n'
        '                "object_name": self.object_name,\n',
        '                "map_type": self.map_type.name.replace("_", " ").title(),\n',
        "dreame/types.py",
    )


def message_summary(t: str) -> str:
    """Messages du robot en débogage : leur nature suffit. Le contenu porte le nom du Wi-Fi, sa borne,
    l'adresse IP (« _otc.info ») et les fichiers de la carte ; les réglages changés ont leur ligne."""
    return replace_once(
        t,
        '        _LOGGER.debug("Message Callback: %s", message)\n',
        "        _LOGGER.debug(\n"
        '            "Message Callback: %s %s",\n'
        '            message.get("method"),\n'
        '            [f"{p.get(\'siid\')}.{p.get(\'piid\')}" for p in message.get("params") or [] if isinstance(p, dict)],\n'
        "        )\n",
        "dreame/device.py",
    )


def map_answer_summary(t: str) -> str:
    """Carte demandée au robot : le débogage écrivait la carte entière (plan, noms des pièces)."""
    return replace_once(
        t,
        '            _LOGGER.info("Response from device %s", out)\n',
        '            _LOGGER.info("Response from device: properties %s", [prop.get("piid") for prop in out])\n',
        "dreame/map.py",
    )


def unrecorded_map(t: str) -> str:
    """Caméras de la carte : aucun attribut dans l'historique. L'amont en excluait une partie ; murs,
    zones interdites, meubles, obstacles et base allaient dans la base de données et ses sauvegardes."""
    where = "camera.py"
    t = replace_once(t, "from .recorder import CAMERA_UNRECORDED_ATTRIBUTES\n", "", where)
    t = replace_once(
        t,
        "from homeassistant.const import STATE_UNAVAILABLE, CONTENT_TYPE_MULTIPART\n",
        "from homeassistant.const import MATCH_ALL, STATE_UNAVAILABLE, CONTENT_TYPE_MULTIPART\n",
        where,
    )
    return replace_once(
        t,
        "    _unrecorded_attributes = frozenset(CAMERA_UNRECORDED_ATTRIBUTES)\n",
        "    _unrecorded_attributes = frozenset({MATCH_ALL})\n",
        where,
    )


def unrecorded_wifi(t: str) -> str:
    """Aspirateur : le Wi-Fi (nom, signal, adresse IP) n'est plus enregistré à chaque variation du
    signal. Le reste du fichier servait à une fonction que HA n'appelle plus."""
    where = "recorder.py"
    t = drop(t, where, "CAMERA_UNRECORDED_ATTRIBUTES", "exclude_attributes")
    t = replace_once(t, "from homeassistant.core import callback\n\n", "", where)
    t = replace_once(
        t,
        "\n\nVACUUM_UNRECORDED_ATTRIBUTES = {\n",
        "\nfrom .dreame.const import ATTR_AP\n\nVACUUM_UNRECORDED_ATTRIBUTES = {\n    ATTR_AP,\n",
        where,
    )
    return prune_import(t, ".dreame", where)


def diagnostics_without_places(t: str) -> str:
    """Diagnostics : ni la ville du robot, ni les fichiers de ses cartes (leur nom porte les
    identifiants du compte et du robot)."""
    where = "diagnostics.py"
    t = replace_once(
        t,
        "EXCLUDED_KEYS = [\n",
        "EXCLUDED_KEYS = [\n"
        '    "CURRENT_CITY",\n'
        '    "MAP_LIST",\n'
        '    "RECOVERY_MAP_LIST",\n'
        '    "SABBATH_CITY_CODE",\n',
        where,
    )
    t = replace_once(t, '    "object_name",\n', '    "obj_name",\n    "object_name",\n', where)
    return replace_once(
        t,
        "for key in ('\"object_name\"', '\"mapobj\"', *packed)",
        "for key in ('\"object_name\"', '\"obj_name\"', '\"mapobj\"', *packed)",
        where,
    )


def device_table(t: str) -> str:
    """Table compressée en base64 : dire ce que c'est."""
    return replace_once(
        t,
        "DEVICE_INFO: Final = (\n",
        "# Table des modèles (familles, capacités, vecteurs de déchiffrement des cartes) : du JSON compressé, sans code.\n"
        "# Pour la lire : json.loads(zlib.decompress(base64.b64decode(DEVICE_INFO), zlib.MAX_WBITS | 32))\n"
        "DEVICE_INFO: Final = (\n",
        "dreame/const.py",
    )


def patch_privacy() -> None:
    edit(WORK / "dreame" / "device.py", lambda t: message_summary(wifi_access_point(t)))
    edit(WORK / "dreame" / "map.py", map_answer_summary)
    edit(WORK / "dreame" / "types.py", backup_without_its_file)
    edit(WORK / "dreame" / "const.py", device_table)
    edit(WORK / "camera.py", unrecorded_map)
    edit(WORK / "recorder.py", unrecorded_wifi)
    edit(WORK / "diagnostics.py", diagnostics_without_places)
