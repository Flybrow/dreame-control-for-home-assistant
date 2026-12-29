"""Actions du robot : leur description (services.yaml) et leur inscription (services.py).

Home Assistant demande d'inscrire les actions au chargement de l'intégration. L'amont attendait celui du robot :
tant qu'il était injoignable, ses actions n'existaient pas, et HA signalait comme fausse une automatisation
correcte (« utilise une action inconnue »), en demandant d'en retirer l'action."""

from __future__ import annotations

import ast
import re
import textwrap

from .tools import DOMAIN, OVERLAY, UPSTREAM_DOMAIN, WORK, drop, edit, fail, regex_sub, replace_once

# Début du fichier livré ; les inscriptions de l'amont suivent, telles quelles.
SERVICES = '''"""Actions of the robot, registered with the integration: known even while the robot is unreachable."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.camera import DOMAIN as CAMERA_DOMAIN
from homeassistant.components.vacuum import DOMAIN as VACUUM_DOMAIN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_platform_entity_service
from homeassistant.helpers.typing import VolDictType

from .camera import DreameVacuumCameraEntity
from .const import DOMAIN
from .control.admin_services import ADMIN_SERVICES
from .vacuum import DreameVacuum


def by_room(value: Any) -> vol.Schema:
    """A value for each room, by its number."""
    return vol.Schema({vol.All(vol.Coerce(int), vol.Coerce(str)): value})


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the robot."""

    def register(name: str, schema: VolDictType, method: str, entity_domain: str = VACUUM_DOMAIN) -> None:
        async_register_platform_entity_service(
            hass,
            DOMAIN,
            name,
            admin_only=name in ADMIN_SERVICES,
            entity_domain=entity_domain,
            func=method,
            schema=schema,
        )

    register("update", {}, DreameVacuumCameraEntity.async_update.__name__, CAMERA_DOMAIN)

'''


# Champs qui donnent une valeur par pièce : forme annoncée par l'amont, puis forme vérifiée (`by_room`). Mur : tel que
# la carte exportée le donne (deux fois ses extrémités, son type, sa direction), jamais arrondi.
ROOM_VALUES = (
    ('vol.Required("type")', "list[int]", "vol.ExactSequence([vol.Coerce(int), vol.Coerce(int), vol.Any(None, vol.Coerce(str))])"),
    ('vol.Required("material")', "list[int]", "vol.ExactSequence([vol.Coerce(int), vol.Any(None, vol.Coerce(int))])"),
    ('vol.Required("mop_type")', "str", 'vol.All(vol.Coerce(str), vol.Upper, vol.In(["A", "B", "C"]))'),
    ('vol.Optional("walls")', "list[int]", "[vol.ExactSequence([vol.Any(int, float)] * 8 + [vol.Any(None, int, float)] * 3)]"),
)


def patch_services() -> None:
    edit(WORK / "services.yaml", described)
    moved = []

    def fn(t: str) -> str:
        t, actions = without_registrations(checked_actions(t))
        moved.append(actions)
        return t

    edit(WORK / "vacuum.py", fn)
    names = "".join(f"    {name},\n" for name in ["DOMAIN", *re.findall(r"\bCONSUMABLE_\w+", moved[0])])
    head = replace_once(SERVICES, "from .const import DOMAIN\n", f"from .const import (\n{names})\n", "services.py")
    (WORK / "services.py").write_text(head + moved[0], encoding="utf-8", newline="\n")
    edit(WORK / "camera.py", without_update)
    edit(WORK / "__init__.py", registered_with_the_integration)
    edit(WORK / "dreame" / "device.py", lambda t: drop(t, "dreame/device.py", "DreameVacuumDevice.set_low_lying_area"))


def described(t: str) -> str:
    # Cibles des actions : nos entités, sinon le sélecteur d'entité de l'éditeur reste vide.
    t = regex_sub(t, rf"(?m)integration: {UPSTREAM_DOMAIN}$", f"integration: {DOMAIN}", "services.yaml", 10)
    # Carte à supprimer : numéro obligatoire (voir checked_actions).
    t = replace_once(
        t,
        "vacuum_delete_map:\n"
        "  target:\n"
        "    entity:\n"
        f"      integration: {DOMAIN}\n"
        "      domain: vacuum\n"
        "  fields:\n"
        "    map_id:\n"
        "      example: 14\n"
        "      required: false\n",
        "vacuum_delete_map:\n"
        "  target:\n"
        "    entity:\n"
        f"      integration: {DOMAIN}\n"
        "      domain: vacuum\n"
        "  fields:\n"
        "    map_id:\n"
        "      example: 14\n"
        "      required: true\n",
        "services.yaml",
    )
    # Champs acceptés mais pas proposés, et un consommable proposé sous un nom que l'action refuse.
    t = replace_once(
        t,
        "    velocity:\n",
        '    prompt:\n      example: "true"\n      required: false\n      selector:\n        boolean:\n    velocity:\n',
        "services.yaml",
    )
    t = replace_once(
        t,
        '    mop_temperature:\n      example: "[0,0,1,0,1]"\n',
        '    custom_mopping_route:\n      example: "[0,1,2,-1,0]"\n      required: false\n      selector:\n        object:\n'
        '    cleaning_route:\n      example: "[1,1,2,3,1]"\n      required: false\n      selector:\n        object:\n'
        '    mop_temperature:\n      example: "[0,0,1,0,1]"\n',
        "services.yaml",
    )
    t = replace_once(t, '            - "dirty_water_tank"\n', '            - "dirty_water_channel"\n', "services.yaml")
    # Puis nos propres actions (zones de nettoyage nommées) et celles que l'amont ne décrit pas.
    return t.rstrip("\n") + "\n" + (OVERLAY / "services.yaml").read_text(encoding="utf-8")


def checked_actions(t: str) -> str:
    # Zones basses : le pilote refuse toujours de les modifier. Action retirée.
    t = regex_sub(
        t,
        r'    platform\.async_register_entity_service\(\n        "vacuum_set_low_lying_area",\n.*?\n    \)\n\n',
        "",
        "vacuum.py",
    )
    t = drop(t, "vacuum.py", "DreameVacuum.async_set_low_lying_area")
    # Valeurs par pièce : ce que le pilote en attend. L'amont ne vérifiait rien (« vol.Any(dict[…]) » accepte
    # tout) : une erreur technique (TypeError), parfois une fois la première pièce changée. Un numéro de pièce écrit
    # sans guillemets est compris (le pilote cherche son texte).
    for field, before, value in ROOM_VALUES:
        t = replace_once(t, f"{field}: vol.Any(dict[str, {before}]),\n", f"{field}: by_room({value}),\n", "vacuum.py")
    # Carte à supprimer : numéro obligatoire. Annoncé facultatif, son absence donnait une
    # erreur incompréhensible (TypeError) ; on ne devine pas quelle carte supprimer.
    return replace_once(
        t,
        '        "vacuum_delete_map",\n'
        "        {\n"
        '            vol.Optional("map_id"): cv.positive_int,\n',
        '        "vacuum_delete_map",\n'
        "        {\n"
        '            vol.Required("map_id"): cv.positive_int,\n',
        "vacuum.py",
    )


def without_registrations(t: str) -> tuple[str, str]:
    """La plateforme sans l'inscription des actions, et cette inscription : « register(nom, champs, méthode) »."""
    start = "    platform = entity_platform.current_platform.get()\n\n"
    end = "    async_add_entities([DreameVacuum(coordinator)])\n"
    if t.count(start) != 1 or t.count(end) != 1 or t.index(start) > t.index(end):
        fail("vacuum.py : inscription des actions introuvable")
    head, _, rest = t.partition(start)
    block, _, tail = rest.partition(end)
    actions = block.replace("    platform.async_register_entity_service(\n", "    register(\n").rstrip("\n") + "\n"
    # Un paramètre de plus (réponse, fonctions exigées…) serait perdu sans bruit.
    for node in ast.parse(textwrap.dedent(actions)).body:
        call = node.value if isinstance(node, ast.Expr) else None
        plain = isinstance(call, ast.Call) and ast.unparse(call.func) == "register" and len(call.args) == 3 and not call.keywords
        if not plain or not ast.unparse(call.args[2]).startswith("DreameVacuum."):
            fail(f"vacuum.py : inscription inattendue, ligne {node.lineno} des actions")
    return head + end + tail, actions


def without_update(t: str) -> str:
    """Action « update » des caméras : inscrite avec les autres."""
    return replace_once(
        t,
        "        platform = entity_platform.current_platform.get()\n"
        '        platform.async_register_entity_service("update", {}, DreameVacuumCameraEntity.async_update.__name__)\n',
        "",
        "camera.py",
    )


def registered_with_the_integration(t: str) -> str:
    where = "__init__.py"
    t = replace_once(
        t,
        "    async_unload_entry_control,\n)\n",
        "    async_unload_entry_control,\n)\nfrom .services import async_setup_services\n",
        where,
    )
    return replace_once(
        t,
        "    await async_setup_control(hass)\n",
        "    async_setup_services(hass)\n    await async_setup_control(hass)\n",
        where,
    )
