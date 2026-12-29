"""Journal du pilote : suivi en débogage, et rien de privé (il est joint à des rapports publics).

Appelé en dernier : les motifs sont ceux du code déjà transformé."""

from __future__ import annotations

import re

from .tools import WORK, edit, fail, regex_sub, replace_once


def quiet_logs() -> None:
    """Messages de suivi du pilote en débogage, comme le demande HA : « info » est réservé à ce qui
    s'adresse à l'utilisateur. Plus de 200 en 5 minutes déclenchaient son avertissement."""
    total = 0
    for name in ("coordinator.py", "dreame/device.py", "dreame/map.py", "dreame/protocol.py"):
        path = WORK / name
        text = path.read_text(encoding="utf-8")
        total += len(re.findall(r"\b_?LOGGER\.info\(", text))
        path.write_text(re.sub(r"\b(_?LOGGER)\.info\(", r"\1.debug(", text), encoding="utf-8", newline="\n")
    if total < 50:
        fail(f"messages « info » du pilote : {total} trouvés, au moins 50 attendus")


def assembled_by_the_log(t: str, where: str) -> str:
    """Valeur donnée à part, pour n'assembler le message que s'il est écrit (règle de HA, vérifiée par ruff)."""
    return regex_sub(t, r'(_LOGGER\.\w+\(\s*)f"([^"{}]*)\{([\w.]+)\}([^"{}]*)"', r'\1"\2%s\4", \3', where)


# Fichiers du compte. Leur nom porte les identifiants du compte et du robot, leur adresse signée donne le
# fichier (le plan du logement) à qui la lit. Compte Xiaomi : l'adresse de connexion porte de quoi ouvrir la
# session, celle d'une demande l'identifiant du robot. Une erreur de `requests` cite l'adresse entière : on en
# écrit la nature.
# Pour chaque fichier du code : message, ce qui le remplace, nombre de fois où il est écrit.
FILES = {
    "coordinator.py": [
        ('LOGGER.debug("Update Host Config: %s", self._host)', 'LOGGER.debug("Update Host Config")', 1),
    ],
    "dreame/device.py": [
        ('_LOGGER.debug("Property MAP_LIST Changed: %s", object_name)', '_LOGGER.debug("Property MAP_LIST Changed")', 1),
        (
            '_LOGGER.debug("Property RECOVERY_MAP_LIST Changed: %s", object_name)',
            '_LOGGER.debug("Property RECOVERY_MAP_LIST Changed")',
            1,
        ),
    ],
    "dreame/map.py": [
        ('_LOGGER.debug("Request map data from cloud %s", url)', '_LOGGER.debug("Request map data from cloud")', 1),
        (
            '_LOGGER.warning("Request map data from cloud failed %s", url)',
            '_LOGGER.warning("Request map data from cloud failed")',
            1,
        ),
        ('_LOGGER.debug("New object name received: %s", object_name)', '_LOGGER.debug("New object name received")', 1),
        ('_LOGGER.debug("Get Map List: %s", self._map_list_object_name)', '_LOGGER.debug("Get Map List")', 1),
        (
            '_LOGGER.debug("Get Recovery Map List: %s", self._recovery_map_list_object_name)',
            '_LOGGER.debug("Get Recovery Map List")',
            1,
        ),
        (
            "_LOGGER.debug(\n"
            '                            "Obstacle image local file name: %s",\n'
            "                            obstacle.file_name,\n"
            "                        )",
            '_LOGGER.debug("Get obstacle image from device")',
            1,
        ),
        (
            '_LOGGER.warning("Failed to get obstacle aes key! (%s)", obstacle.file_name)',
            '_LOGGER.warning("Failed to get obstacle aes key!")',
            1,
        ),
        (
            "_LOGGER.debug(\n"
            '                            "Obstacle image object name: %s",\n'
            "                            object_name,\n"
            "                        )",
            '_LOGGER.debug("Get obstacle image from cloud")',
            1,
        ),
        (
            "_LOGGER.debug(\n"
            '                    "History map object name: %s",\n'
            "                    object_name,\n"
            "                )",
            '_LOGGER.debug("Get history map")',
            1,
        ),
        (
            "_LOGGER.debug(\n"
            '                        "Recovery map object name: %s",\n'
            "                        object_name,\n"
            "                    )",
            '_LOGGER.debug("Get recovery map file")',
            1,
        ),
        ('                    _LOGGER.debug("Recovery map file url: %s = %s", object_name, map_url)\n', "", 1),
    ],
    "dreame/protocol.py": [
        (
            '_LOGGER.warning("Unable to get file at %s: %s", url, ex)',
            '_LOGGER.warning("Unable to get file: %s", type(ex).__name__)',
            2,  # comptes Dreame et Xiaomi
        ),
        (
            '_LOGGER.debug("Get file url result: %s = %s", object_name, api_response)',
            '_LOGGER.debug("Get file url result: %s", (api_response or {}).get("code"))',
            1,
        ),
        (
            '_LOGGER.debug("Get interim file url result: %s = %s", object_name, api_response)',
            '_LOGGER.debug("Get interim file url result: %s", (api_response or {}).get("code"))',
            1,
        ),
        (
            '_LOGGER.warning("Error while executing request: %s %s", url, str(ex))',
            '_LOGGER.warning("Error while executing request: %s", type(ex).__name__)',
            1,
        ),
        (
            '_LOGGER.warning("Async api call %s failed: %s", item[1], ex)',
            '_LOGGER.warning("Async api call failed: %s", type(ex).__name__)',
            2,  # comptes Dreame et Xiaomi
        ),
        (
            '_LOGGER.error("2FA failed: Could not parse identity/list JSON. Error: %s", e)',
            '_LOGGER.error("2FA failed: Could not parse identity/list JSON. Error: %s", type(e).__name__)',
            1,
        ),
        *(
            (f'("{message}: %s", ex)', f'("{message}: %s", type(ex).__name__)', 1)
            for message in (
                "Login step 1 failed",
                "Login step 2 failed",
                "Login step 3 failed",
                "Failed to send 2FA code",
                "2FA: Could not follow phone confirmation step. Error",
                "2FA Exception",
            )
        ),
    ],
}


def files_not_logged(t: str, where: str) -> str:
    for old, new, count in FILES[where]:
        if t.count(old) != count:
            fail(f"message du journal introuvable ou ambigu dans {where} : {old[:70]!r}")
        t = t.replace(old, new)
    return t


def maps_in_brief(t: str) -> str:
    """Cartes reçues : leur nature suffit. Le débogage écrivait la carte entière (plan, noms des pièces et
    des étages)."""
    where = "dreame/map.py"
    t = replace_once(
        t,
        '            _LOGGER.debug("Response from device %s", out)\n',
        '            _LOGGER.debug("Response from device: properties %s", [prop.get("piid") for prop in out])\n',
        where,
    )
    t = replace_once(
        t,
        '        _LOGGER.debug("Map Data Json: %s", data_json)\n',
        '        _LOGGER.debug("Map Data Json: %s", list(data_json))\n',
        where,
    )
    return replace_once(
        t,
        "                        _LOGGER.debug(\n"
        '                            "Decode saved map %s: %s",\n'
        "                            saved_map_data.map_id,\n"
        "                            saved_map_data.map_name,\n"
        "                        )\n",
        '                        _LOGGER.debug("Decode saved map %s", saved_map_data.map_id)\n',
        where,
    )


def messages_in_brief(t: str) -> str:
    """Messages du robot : leur nature suffit. Le contenu porte le nom du Wi-Fi, sa borne, l'adresse IP
    (« _otc.info ») et les fichiers de la carte ; les réglages changés ont leur ligne, sans leur valeur
    quand elle est privée."""
    where = "dreame/device.py"
    t = replace_once(
        t,
        '        _LOGGER.debug("Message Callback: %s", message)\n',
        "        _LOGGER.debug(\n"
        '            "Message Callback: %s %s",\n'
        '            message.get("method"),\n'
        '            [f"{p.get(\'siid\')}.{p.get(\'piid\')}" for p in message.get("params") or [] if isinstance(p, dict)],\n'
        "        )\n",
        where,
    )
    t = replace_once(
        t,
        "                    if not custom_property:\n                        if current_value is not None:\n",
        "                    if not custom_property:\n"
        "                        if did in PRIVATE_PROPERTIES:\n"
        '                            _LOGGER.debug("Property %s Changed", DreameVacuumProperty(did).name)\n'
        "                        elif current_value is not None:\n",
        where,
    )
    return replace_once(t, "    DISCARDED_PROPERTIES,\n", "    DISCARDED_PROPERTIES,\n    PRIVATE_PROPERTIES,\n", where)


def edits_in_brief(t: str) -> str:
    """Actions : sans leur contenu pour les éditions de la carte et les raccourcis (noms donnés aux pièces,
    coordonnées des zones)."""
    where = "dreame/device.py"
    t = replace_once(
        t,
        "        map_action = bool(action is DreameVacuumAction.REQUEST_MAP or action is DreameVacuumAction.UPDATE_MAP_DATA)\n",
        "        map_action = bool(action is DreameVacuumAction.REQUEST_MAP or action is DreameVacuumAction.UPDATE_MAP_DATA)\n"
        "        ## They carry the names and the places given by the user\n"
        '        logged = "" if map_action or action is DreameVacuumAction.SHORTCUTS else parameters\n',
        where,
    )
    for old, new in (
        ('_LOGGER.debug("Send action %s %s", action.name, parameters)', '_LOGGER.debug("Send action %s %s", action.name, logged)'),
        (
            '_LOGGER.error("Send action failed %s (%s): %s", action.name, parameters, result)',
            '_LOGGER.error("Send action failed %s (%s): %s", action.name, logged, result)',
        ),
        ('_LOGGER.debug("Send action UPDATE_MAP_DATA async %s", parameters)', '_LOGGER.debug("Send action UPDATE_MAP_DATA async")'),
        (
            "_LOGGER.error(\n"
            '                    "Send action failed UPDATE_MAP_DATA async (%s): %s",\n'
            "                    parameters,\n"
            "                    result,\n"
            "                )",
            '_LOGGER.error("Send action failed UPDATE_MAP_DATA async: %s", result)',
        ),
    ):
        t = replace_once(t, old, new, where)
    return t


def requests_in_brief(t: str) -> str:
    """Les mêmes actions, là où elles partent."""
    where = "dreame/protocol.py"
    for name in ("Send Action Async", "Send Action"):
        t = replace_once(
            t,
            f'_LOGGER.debug("{name}: %s.%s %s", siid, aiid, parameters)',
            f'_LOGGER.debug("{name}: %s.%s", siid, aiid)',
            where,
        )
    return t


def answers_in_brief(t: str) -> str:
    """Réponses des serveurs. Incomplète, elle décrit quand même le robot (adresse, Wi-Fi) : son code suffit. En
    échec, son début : l'amont écrivait la page d'erreur entière, qui peut donner l'adresse du logement."""
    where = "dreame/protocol.py"
    t = replace_once(
        t,
        '_LOGGER.debug("Get Device OTC Info Retrying with fallback... (%s)", response)',
        '_LOGGER.debug("Get Device OTC Info Retrying with fallback... (%s)", response["code"])',
        where,
    )
    t = replace_once(
        t,
        '_LOGGER.warning("Failed to execute api call: %s", api_response)',
        '_LOGGER.warning("Failed to execute api call: %s %s", api_response.get("code"), api_response.get("msg"))',
        where,
    )
    t = replace_once(
        t,
        '_LOGGER.warning("Execute api call failed with response: %s", response.text)',
        '_LOGGER.warning("Execute api call failed with response: %s", response.text[:200])',
        where,
    )
    return regex_sub(
        t, r'(_LOGGER\.\w+\([^\n]*, content)(\.decode\("utf-8", "replace"\)\))', r"\1[:200]\2", where, 6
    )


def patch_logs() -> None:
    quiet_logs()
    for where in ("dreame/map.py", "dreame/protocol.py"):
        edit(WORK / where, lambda t, where=where: assembled_by_the_log(t, where))
    for where in FILES:
        edit(WORK / where, lambda t, where=where: files_not_logged(t, where))
    edit(WORK / "dreame" / "map.py", maps_in_brief)
    edit(WORK / "dreame" / "device.py", lambda t: edits_in_brief(messages_in_brief(t)))
    edit(WORK / "dreame" / "protocol.py", lambda t: answers_in_brief(requests_in_brief(t)))
