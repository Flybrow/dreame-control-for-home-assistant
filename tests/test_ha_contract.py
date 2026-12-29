"""Ce que Home Assistant attend d'une intégration : laisser ce qu'il garde pour lui (membres `@final`, mémoire
des autres composants), nommer ses entités à sa façon, tenir son journal en anglais et n'y rien écrire de
privé."""

import ast
import importlib
import inspect
import re
import textwrap
from functools import cache
from pathlib import Path

from homeassistant.helpers import device_registry as dr, entity_registry as er, intent
from homeassistant.helpers.entity import Entity

from .simulated_robot import simulated, started

PACKAGE = "custom_components.dreame_control"
INTEGRATION = Path(__file__).resolve().parent.parent / "custom_components" / "dreame_control"
# Images du pilote : aucun code (27 Mo de texte à relire).
SOURCES = [path for path in sorted(INTEGRATION.rglob("*.py")) if path.name != "resources.py"]


def _name(path: Path) -> str:
    return path.relative_to(INTEGRATION).as_posix()


@cache
def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


@cache
def _reserved(cls: type) -> frozenset[str]:
    """Membres que cette classe de HA garde pour elle : ceux marqués `@final`, et la partie d'`Entity` sous
    « DO NOT OVERWRITE », sauf ce que HA y laisse compléter (« To be extended by integrations »)."""
    source = textwrap.dedent(inspect.getsource(cls))
    before, marker, _ = source.partition("# DO NOT OVERWRITE")
    limit = before.count("\n") + 1 if marker else float("inf")
    return frozenset(
        node.name
        for node in ast.parse(source).body[0].body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and (node.lineno > limit or any(ast.unparse(d).endswith("final") for d in node.decorator_list))
        and "To be extended by integrations" not in (ast.get_docstring(node) or "")
    )


def _our_entities() -> dict[str, type]:
    modules = [importlib.import_module(".".join((PACKAGE, *path.relative_to(INTEGRATION).with_suffix("").parts))) for path in SOURCES if path.name != "__init__.py"]
    return {
        f"{module.__name__}.{name}": cls
        for module in modules
        for name, cls in vars(module).items()
        if inspect.isclass(cls) and issubclass(cls, Entity) and cls.__module__ == module.__name__
    }


def test_nothing_reserved_by_home_assistant_is_replaced():
    """L'amont remplaçait `Camera.state` (l'heure de la carte : un état de plus à chaque relevé) et `Entity.enabled`."""
    entities = _our_entities()
    assert len(entities) > 10, "entités introuvables : le test est à revoir"
    replaced = {
        f"{name}.{member} ({base.__name__})"
        for name, cls in entities.items()
        for base in cls.__mro__
        if base.__module__.startswith("homeassistant.")
        for member in vars(cls).keys() & _reserved(base)
    }
    assert replaced == set()


async def test_vacuum_has_the_name_of_its_device(hass):
    """L'aspirateur représente son appareil : il en porte le nom, sans le répéter (« Robot  Robot »), et le
    suit. HA le retrouve donc à ce nom, le seul que l'utilisateur connaisse (commandes vocales)."""

    def found(name):
        match = intent.async_match_targets(hass, intent.MatchTargetsConstraints(name=name, domains={"vacuum"}))
        return [state.entity_id for state in match.states]

    with simulated(hass):
        entry = await started(hass)
        devices, vacuum = dr.async_get(hass), er.async_get(hass).async_get("vacuum.robot")
        assert devices.async_get(vacuum.device_id).name == "Robot"
        assert hass.states.get("vacuum.robot").name == "Robot"
        assert found("Robot") == ["vacuum.robot"]
        devices.async_update_device(vacuum.device_id, name_by_user="Aspirateur du bas")
        await hass.async_block_till_done()
        assert hass.states.get("vacuum.robot").name == "Aspirateur du bas"
        assert found("Aspirateur du bas") == ["vacuum.robot"]
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()


# Mémoire partagée de HA : la nôtre (préfixe du domaine), ou celle qu'un composant rend publique par une clé
# « DATA_… » de son module. image_upload n'en a pas : voir local_map.py.
OUR_KEY = re.compile(r"^f?['\"]?(\{DOMAIN\}|DOMAIN|DATA_|key$|IMAGE_UPLOAD$|AUTOMATIONS$)")


def _shared_keys(tree: ast.Module) -> list[tuple[int, str]]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and ast.unparse(node.value).endswith("hass.data"):
            found.append((node.lineno, ast.unparse(node.slice)))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and ast.unparse(node.func.value).endswith("hass.data"):
            found.append((node.lineno, ast.unparse(node.args[0])))
        elif isinstance(node, ast.Compare) and ast.unparse(node.comparators[-1]).endswith("hass.data"):
            found.append((node.lineno, ast.unparse(node.left)))
    return found


def test_private_data_of_other_components_is_left_alone():
    """La liste des messages de la cloche, par exemple, n'est pas publique : elle se suit par ses événements."""
    keys = [(_name(path), line, key) for path in SOURCES for line, key in _shared_keys(_tree(path))]
    assert len(keys) > 20, "accès introuvables : le test est à revoir"
    assert [f"{file}:{line} {key}" for file, line, key in keys if not OUR_KEY.match(key)] == []


FRENCH = re.compile(r"[àâçéèêëîïôûùœ«»]| : |\b(?:le|la|les|des|une|pas|pour|dans|sur|est|aucun|non|carte|impossible)\b", re.I)
LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log"}


def _log_arguments(tree: ast.Module) -> list[tuple[int, ast.expr]]:
    """Ce qui est donné au journal : par `LOGGER.…(…)`, ou par `log_failure(…)` qui l'écrit pour les autres."""
    return [
        (node.lineno, argument)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            isinstance(node.func, ast.Attribute) and node.func.attr in LOG_METHODS and ast.unparse(node.func.value).endswith("LOGGER")
            or isinstance(node.func, ast.Name) and node.func.id == "log_failure"
        )
        for argument in node.args
    ]


def test_log_is_in_english():
    """Le journal de HA est en anglais : le nôtre se lit avec, et se cherche dans les rapports de problème."""
    texts = [
        (_name(path), line, part.value)
        for path in SOURCES
        for line, argument in _log_arguments(_tree(path))
        for part in ast.walk(argument)
        if isinstance(part, ast.Constant) and isinstance(part.value, str)
    ]
    assert len(texts) > 100, "messages introuvables : le test est à revoir"
    assert [f"{file}:{line} {text}" for file, line, text in texts if FRENCH.search(text)] == []


# Nom d'un fichier du compte (il en porte les identifiants), adresse signée (elle donne le fichier à qui la
# lit), contenu d'une carte, nom donné à un étage, adresse et jeton du robot.
PRIVATE = re.compile(r"(object_name|file_name|map_name|custom_name|url|data_json|raw_map|raw_data|host|token|password|username)$")
# Leur taille, leurs clés ou leur présence n'en disent rien.
HARMLESS = {"len", "list", "bool", "type"}


def _names(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in HARMLESS:
        return []
    own = [node.id] if isinstance(node, ast.Name) else [node.attr] if isinstance(node, ast.Attribute) else []
    return own + [name for child in ast.iter_child_nodes(node) for name in _names(child)]


def test_log_gets_nothing_private():
    """Le journal de débogage est joint aux rapports publics."""
    names = [
        (_name(path), line, name)
        for path in SOURCES
        for line, argument in _log_arguments(_tree(path))
        for name in _names(argument)
    ]
    assert len(names) > 200, "arguments introuvables : le test est à revoir"
    assert [f"{file}:{line} {name}" for file, line, name in names if PRIVATE.search(name)] == []


# Réponse d'un serveur, ou la valeur qu'il y range : sans découpe (`[:200]`) ni choix d'une clé.
WHOLE_ANSWER = re.compile(
    r"\bcontent\b(?!\[)|\bresponse\.text\b(?!\[)|\b(?:api_)?response\b(?!\[|\.| or \{\}\)\.get)"
)


def test_log_gets_the_beginning_of_an_answer():
    """Réponse d'un compte : son début suffit à comprendre un échec ; la suite décrit le robot et son réseau."""
    module = _tree(INTEGRATION / "dreame" / "protocol.py")
    said = [(line, ast.unparse(argument)) for line, argument in _log_arguments(module) if not isinstance(argument, ast.Constant)]
    assert sum("content[:" in text for _line, text in said) > 5, "réponses introuvables : le test est à revoir"
    assert [f"{line} {text}" for line, text in said if WHOLE_ANSWER.search(text)] == []


def test_log_does_not_quote_the_errors_of_requests():
    """Compte Xiaomi : une erreur de `requests` cite l'adresse demandée, qui porte de quoi ouvrir la session. Le
    journal en dit la nature (`type(ex).__name__`), sans la trace."""
    module = _tree(INTEGRATION / "dreame" / "protocol.py")
    client = next(node for node in module.body if getattr(node, "name", None) == "DreameVacuumMiHomeCloudProtocol")
    caught = {node.name for node in ast.walk(client) if isinstance(node, ast.ExceptHandler) and node.name}
    assert caught, "erreurs introuvables : le test est à revoir"
    assert [f"{line} {name}" for line, argument in _log_arguments(client) for name in _names(argument) if name in caught] == []
    assert [node.lineno for node in ast.walk(client) if isinstance(node, ast.keyword) and node.arg == "exc_info"] == []
