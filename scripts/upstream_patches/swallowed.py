"""Erreurs avalées : l'amont écrivait « except: pass ». Rien ne disait ce qui avait échoué, et même l'arrêt
demandé par Python y passait. Ce qui suit se déroule comme avant ; l'erreur se lit au journal : en débogage
quand la suite s'en remet seule (le relevé suivant relit la même chose), en avertissement quand il manque quelque
chose à l'utilisateur.

Passe sur le code définitif. Une capture muette de plus dans l'amont arrête la synchro : la lire avant de
l'ajouter ici."""

from __future__ import annotations

import ast
import re

from .tools import WORK, edit, fail, replace_once

# Lectures et ordres : l'erreur dit elle-même ce qui manque.
REASON = 'debug("{}: %s", ex)'
MISSED = 'warning("{}: %s", ex)'
# Imprévu : la trace.
TRACE = 'debug("{}", exc_info=True)'
# Échanges avec les serveurs : la nature de l'erreur, comme dans logs.py.
KIND = 'debug("{}: %s", type(ex).__name__)'

# Captures muettes de chaque fichier, dans l'ordre : fonction, forme et texte du message.
SILENT = {
    "diagnostics.py": [("_sanitize", TRACE, "Value left as it is in the diagnostics")],
    "flow_base.py": [("async_remove", TRACE, "Error while disconnecting")],
    "dreame/device.py": [
        ("_map_list_changed", TRACE, "Property MAP_LIST not understood"),
        ("_map_recovery_status_changed", REASON, "Property MAP_RECOVERY_STATUS not read again"),
        ("_map_backup_status_changed", REASON, "Property MAP_BACKUP_STATUS not read again"),
        ("_keep_alive_changed", REASON, "Property KEEP_ALIVE not sent"),
        ("_water_tank_changed", REASON, "Cleaning mode not set to sweeping"),
        ("_water_tank_changed", TRACE, "Cleaning modes not adapted to the water tank"),
        ("_task_status_changed", REASON, "Properties of the task not read again"),
        ("_request_cleaning_history", REASON, "Map of the last cleaning not read"),
        ("_keep_alive_task", REASON, "Property KEEP_ALIVE not read"),
        ("_set_go_to_zone", MISSED, "Settings not changed for the way to the point"),
        ("_restore_go_to_zone", MISSED, "Robot not stopped at the point"),
        ("_restore_go_to_zone", MISSED, "Settings not restored after going to the point"),
        ("connect_device", REASON, "Consent to the image recognition not read"),
        ("clear_low_water_warning", REASON, "Property LOW_WATER_WARNING not read again"),
    ],
    "dreame/map.py": [("decode_map_data_from_partial", TRACE, "Wifi map not understood")],
    "dreame/protocol.py": [
        ("_verify_chain", REASON, "Not a certificate of the private authority"),
        ("_close_conn", KIND, "Connection already lost"),
        ("_on_client_message", KIND, "Message from the device client not understood"),
        ("login", KIND, "Answer to the login not understood"),
        ("check_login", KIND, "Login check failed"),
    ],
    "dreame/types.py": [("_run", 'warning("{}: %s", getattr(function, "__qualname__", function), exc_info=True)', "Timer task failed")],
}

# Captures nues qui ont une suite (un message, une valeur de repli) : ce qu'elles attendent.
KNOWN = {
    "dreame/device.py": [
        ("_recovery_map_list_changed", "(AttributeError, TypeError, ValueError)"),  # le nom du fichier, hors JSON
        ("set_property_value", "Exception"),
        ("reload_shortcuts", "Exception"),
    ],
    "dreame/map.py": [
        ("get_obstacle_image", "Exception"),
        ("_read_map_list", "ValueError"),
        ("request_recovery_map_list", "ValueError"),
        ("_optimize", "Exception"),
    ],
    "dreame/protocol.py": [("_auth_failure", "(AttributeError, TypeError, ValueError)"), ("__init__", "Exception")],
}


def handlers(text: str) -> list[tuple[str, ast.ExceptHandler]]:
    """Captures du fichier, dans l'ordre, avec le nom de leur fonction."""
    found = []

    def visit(node: ast.AST, function: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = node.name
        if isinstance(node, ast.ExceptHandler):
            found.append((function, node))
        for child in ast.iter_child_nodes(node):
            visit(child, function)

    visit(ast.parse(text), "")
    return sorted(found, key=lambda pair: pair[1].lineno)


def is_silent(handler: ast.ExceptHandler) -> bool:
    broad = handler.type is None or ast.unparse(handler.type) in ("Exception", "BaseException")
    return broad and all(isinstance(line, ast.Pass) for line in handler.body)


def expected(found: list[tuple[str, ast.ExceptHandler]], functions: list[str], where: str) -> None:
    if [name for name, _ in found] != functions:
        fail(f"erreurs avalées dans {where} : {[f'{name}:{h.lineno}' for name, h in found]}, attendu {functions}")


def reported(t: str, where: str) -> str:
    """Captures muettes : une ligne au journal."""
    found = [pair for pair in handlers(t) if is_silent(pair[1])]
    expected(found, [function for function, *_ in SILENT[where]], where)
    logger = "_LOGGER" if where.startswith("dreame/") else "LOGGER"
    lines = t.split("\n")
    for (_, handler), (_, form, message) in zip(found, SILENT[where], strict=True):
        margin = " " * handler.col_offset
        lines[handler.lineno - 1] = f"{margin}except Exception{' as ex' if re.search(r'\bex\b', form) else ''}:"
        lines[handler.body[0].lineno - 1] = f"{margin}    {logger}.{form.format(message)}"
    return "\n".join(lines)


def named(t: str, where: str) -> str:
    """Captures nues qui ont une suite : les erreurs attendues, sans l'arrêt demandé par Python."""
    found = [pair for pair in handlers(t) if pair[1].type is None]
    expected(found, [function for function, _ in KNOWN.get(where, [])], where)
    lines = t.split("\n")
    for (_, handler), (_, kinds) in zip(found, KNOWN.get(where, []), strict=True):
        lines[handler.lineno - 1] = f"{' ' * handler.col_offset}except {kinds}:"
    return "\n".join(lines)


# Suites qui ne disaient rien non plus, et journal des fichiers qui n'en avaient pas.
ALSO = {
    "diagnostics.py": [
        ("from .dreame import (\n    DreameVacuumAutoSwitchProperty,\n", "from .const import LOGGER\nfrom .dreame import (\n    DreameVacuumAutoSwitchProperty,\n"),
    ],
    "dreame/types.py": [
        ("import math\nimport json\n", "import logging\nimport math\nimport json\n"),
        (
            "from homeassistant.util import dt as dt_util\n",
            "from homeassistant.util import dt as dt_util\n\n_LOGGER = logging.getLogger(__name__)\n",
        ),
    ],
    # Raccourcis montrés sans leurs tâches, si le robot ne les donne pas.
    "dreame/device.py": [
        (
            '                            return self.call_shortcut_action_async(callback, "GET_COMMANDS")\n'
            "                    except Exception:\n",
            '                            return self.call_shortcut_action_async(callback, "GET_COMMANDS")\n'
            "                    except Exception as ex:\n"
            '                        _LOGGER.debug("Tasks of the shortcuts not read: %s", ex)\n',
        ),
    ],
    # Carte illisible dès le démarrage : l'amont ne le disait que d'une carte déjà lue une fois.
    "dreame/map.py": [
        (
            "                if self._error_callback:\n                    self._error_callback(DeviceException(ex))\n",
            "                if self._error_callback:\n                    self._error_callback(DeviceException(ex))\n"
            '            else:\n                _LOGGER.debug("Map update still failing", exc_info=True)\n',
        ),
    ],
    # Compte Xiaomi : session vérifiée, sans réponse du serveur.
    "dreame/protocol.py": [
        (
            "                    except Exception:\n                        retries += 1\n                        http_response = None\n",
            "                    except Exception as ex:\n"
            '                        _LOGGER.debug("Login check without an answer: %s", type(ex).__name__)\n'
            "                        retries += 1\n"
            "                        http_response = None\n",
        ),
    ],
}


def patch_swallowed() -> None:
    for where in SILENT:

        def fn(t: str, where: str = where) -> str:
            t = named(reported(t, where), where)
            for old, new in ALSO.get(where, []):
                t = replace_once(t, old, new, where)
            return t

        edit(WORK / where, fn)
