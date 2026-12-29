"""Parcours de configuration : import depuis Dreame Vacuum."""

import logging
import threading
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from miio.exceptions import DeviceException as MiioException
from miio.miioprotocol import MiIOProtocol

from custom_components.dreame_control import flow_base, update_listener
from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.dreame.exceptions import DeviceException

from .ha_tools import MockConfigEntry

SOURCE_DATA = {"name": "Robot", "host": "1.2.3.4", "token": "t", "username": "u", "password": "p", "country": "de", "mac": "aa:bb:cc:dd:ee:ff", "did": 1, "account_type": "mi"}


def _patch_setup():
    return (
        patch("custom_components.dreame_control.async_setup", return_value=True),
        patch("custom_components.dreame_control.async_setup_entry", return_value=True),
        patch("homeassistant.config_entries.async_process_deps_reqs", return_value=None),
    )


async def test_import_from_dreame_vacuum(hass):
    MockConfigEntry(
        domain="dreame_vacuum",
        unique_id="aa:bb:cc:dd:ee:ff",
        title="DreameBot D10 Plus",
        data=SOURCE_DATA,
        options={"notify": [], "dvc_key": "secret"},
    ).add_to_hass(hass)

    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.MENU
        assert result["step_id"] == "start"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "import_tasshack"})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "DreameBot D10 Plus"
    assert result["data"] == SOURCE_DATA
    assert "dvc_key" not in result["options"]
    assert result["result"].unique_id == "aa:bb:cc:dd:ee:ff"


async def test_no_menu_without_dreame_vacuum(hass):
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_menu_account_choice_opens_the_account_form(hass):
    """Menu : « compte » ouvre le formulaire de connexion du flux amont, sans reproposer le menu."""
    MockConfigEntry(domain="dreame_vacuum", unique_id="aa:bb:cc:dd:ee:ff", title="DreameBot D10 Plus", data=SOURCE_DATA).add_to_hass(hass)
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.MENU
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "account"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_import_aborts_when_the_source_was_configured_meanwhile(hass):
    """Robot importé entre-temps (autre onglet) : plus rien à importer, pas de doublon."""
    MockConfigEntry(domain="dreame_vacuum", unique_id="aa:bb:cc:dd:ee:ff", title="DreameBot D10 Plus", data=SOURCE_DATA).add_to_hass(hass)
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.MENU
        MockConfigEntry(domain=DOMAIN, unique_id="aa:bb:cc:dd:ee:ff").add_to_hass(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "import_tasshack"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "nothing_to_import"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


def _two_sources(hass):
    first = MockConfigEntry(domain="dreame_vacuum", unique_id="aa:bb:cc:dd:ee:01", title="Étage", data={**SOURCE_DATA, "mac": "aa:bb:cc:dd:ee:01"})
    second = MockConfigEntry(domain="dreame_vacuum", unique_id="aa:bb:cc:dd:ee:02", title="Rez-de-chaussée", data={**SOURCE_DATA, "mac": "aa:bb:cc:dd:ee:02"})
    first.add_to_hass(hass)
    second.add_to_hass(hass)
    return first, second


async def test_import_with_several_robots_asks_which_one(hass):
    """Plusieurs robots Dreame Vacuum : liste au choix, puis import de celui choisi."""
    _first, second = _two_sources(hass)
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "import_tasshack"})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "import_tasshack"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"source_entry": second.entry_id})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Rez-de-chaussée"
    assert result["result"].unique_id == "aa:bb:cc:dd:ee:02"


async def test_import_aborts_when_the_chosen_robot_is_gone(hass):
    """Robot choisi importé (ou retiré) entre l'affichage de la liste et sa validation :
    abandon, jamais l'import d'un autre robot à sa place."""
    _first, second = _two_sources(hass)
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "import_tasshack"})
        assert result["type"] is FlowResultType.FORM
        MockConfigEntry(domain=DOMAIN, unique_id=second.unique_id).add_to_hass(hass)
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"source_entry": second.entry_id})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "nothing_to_import"
    assert [e.unique_id for e in hass.config_entries.async_entries(DOMAIN)] == [second.unique_id]


async def test_secrets_are_masked_and_never_prefilled(hass):
    """Mot de passe et jeton : champs masqués, jamais pré-remplis (ni le mot de passe
    enregistré renvoyé au navigateur à la réauthentification)."""
    import voluptuous as vol
    from homeassistant.helpers.selector import TextSelector, TextSelectorType

    from custom_components.dreame_control.config_flow import DreameControlFlowHandler
    from custom_components.dreame_control.flow_base import ACCOUNT_TYPE_DREAME, ACCOUNT_TYPE_MI

    def secrets(schema):
        found = {}
        for key, value in schema.schema.items():
            if str(key) in ("password", "token"):
                found[str(key)] = (key.default, value)
        return found

    flow = DreameControlFlowHandler()
    flow.hass = hass
    flow.username, flow.password, flow.token, flow.host = "u", "secret-stored", "tok-stored", "1.2.3.4"
    schemas = []
    for account, reauth in ((ACCOUNT_TYPE_MI, False), (ACCOUNT_TYPE_DREAME, False), (ACCOUNT_TYPE_MI, True)):
        flow.account_type, flow.reauth = account, reauth
        schemas.append(flow.login_schema)
    result = await flow.async_step_local()
    schemas.append(result["data_schema"])
    for schema in schemas:
        for name, (default, value) in secrets(schema).items():
            assert default is vol.UNDEFINED, name
            assert isinstance(value, TextSelector) and value.config["type"] == TextSelectorType.PASSWORD, name
    assert sum(len(secrets(s)) for s in schemas) == 4


async def test_adding_an_integration_keeps_a_pending_reconnection(hass):
    """Mot de passe changé : la reconnexion demandée par HA reste proposée quand on ouvre (puis
    referme) « Ajouter une intégration ». Un ajout resté ouvert, lui, est bien remplacé."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="aa:bb:cc:dd:ee:01", title="Robot", data=SOURCE_DATA)
    entry.add_to_hass(hass)
    sources = lambda: sorted(f["context"]["source"] for f in hass.config_entries.flow.async_progress())
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        entry.async_start_reauth(hass)
        await hass.async_block_till_done()
        assert sources() == ["reauth"]
        await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert sources() == ["reauth", "user"]
        second = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert sources() == ["reauth", "user"]
        hass.config_entries.flow.async_abort(second["flow_id"])
        assert sources() == ["reauth"]


async def _with_a_token(hass, token, method="connect", **answer):
    """Robot ajouté sans compte, par son adresse et son jeton ; rend le formulaire qui revient."""
    p1, p2, p3 = _patch_setup()
    protocol = flow_base.DreameVacuumProtocol if method == "connect" else MiIOProtocol
    with p1, p2, p3, patch.object(protocol, method, **answer):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        [choice] = result["data_schema"].schema
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {str(choice): "local"})
        assert result["step_id"] == "local"
        return await hass.config_entries.flow.async_configure(result["flow_id"], {"host": "127.0.0.1", "token": token})


@pytest.mark.parametrize(
    ("failure", "shown", "logged"),
    [
        (DeviceException(key="cloud_unreachable"), "cannot_connect", False),
        (TimeoutError(), "cannot_connect", False),
        (TypeError("défaut du code"), "unknown", True),
    ],
)
async def test_failed_connection_says_why(hass, caplog, failure, shown, logged):
    """Robot injoignable : on le dit. Une erreur imprévue passait aussi pour un robot injoignable, sans une ligne au
    journal."""
    result = await _with_a_token(hass, "0" * 32, side_effect=failure)
    assert (result["type"], result["errors"]) == (FlowResultType.FORM, {"base": shown})
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR and r.name == flow_base.LOGGER.name]
    assert [bool(r.exc_info) for r in errors] == [True] * logged


@pytest.mark.parametrize("token", ["0" * 31, "z" * 32, "²" * 32])
async def test_token_that_cannot_be_one(hass, token):
    """Jeton trop court, ou pas en hexadécimal : c'est le jeton qui ne va pas, pas la connexion."""
    result = await _with_a_token(hass, token, side_effect=AssertionError("connexion tentée"))
    assert result["errors"] == {"base": "wrong_token"}


async def test_robot_that_does_not_answer_on_the_network(hass):
    result = await _with_a_token(hass, "0" * 32, "send", side_effect=MiioException("Unable to discover the device"))
    assert result["errors"] == {"base": "cannot_connect"}


ACCOUNT = {"username": "u", "password": "ancien", "country": "de", "account_type": "mi", "auth_key": "k"}
ROBOT = {"host": "192.0.2.10", "token": "0" * 32, "mac": "AA:BB:CC:DD:EE:01", "did": "1"}


@contextmanager
def _known_robot(hass, *, running, data):
    """Robot déjà configuré, en marche (avec son écouteur) ou non, et réponses de son compte."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="aa:bb:cc:dd:ee:01", title="Robot", data={"name": "Robot", **data})
    entry.add_to_hass(hass)
    entry.mock_state(hass, config_entries.ConfigEntryState.LOADED if running else config_entries.ConfigEntryState.SETUP_RETRY)
    if running:
        entry.add_update_listener(update_listener)
    protocol = MagicMock()
    protocol.cloud.captcha_img = protocol.cloud.verification_url = None
    protocol.cloud.logged_in, protocol.cloud.auth_key = True, data.get("auth_key")
    found = {"name": "Robot", "model": "dreame.vacuum.p2187", "mac": ROBOT["mac"], "did": "1", "localip": ROBOT["host"], "token": ROBOT["token"]}
    protocol.cloud.get_supported_devices.return_value = ([found], [])
    protocol.connect.return_value = {"mac": ROBOT["mac"], "model": "dreame.vacuum.p2187"}
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3, patch.object(flow_base, "DreameVacuumProtocol", return_value=protocol), patch.object(
        hass.config_entries, "async_reload"
    ) as reload:
        yield entry, reload


@pytest.mark.parametrize(
    ("running", "password", "missing"),
    [(True, "nouveau", None), (True, "ancien", None), (False, "nouveau", None), (True, "ancien", "auth_key")],
    ids=["en marche", "en marche, mêmes identifiants", "arrêtée", "en marche, sans clé enregistrée"],
)
async def test_signing_in_again_reloads_the_integration_once(hass, caplog, running, password, missing):
    """Compte refusé pendant que le robot, commandé en local, continue de tourner : la reconnexion
    rechargeait l'intégration deux fois, et Home Assistant n'accepte plus cette façon de faire."""
    data = {key: value for key, value in {**ACCOUNT, **ROBOT}.items() if key != missing}
    with _known_robot(hass, running=running, data=data) as (entry, reload):
        entry.async_start_reauth(hass)
        await hass.async_block_till_done()
        (flow,) = hass.config_entries.flow.async_progress()
        await hass.config_entries.flow.async_configure(flow["flow_id"], {})
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"username": "u", "password": password})
        await hass.async_block_till_done()
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "reauth_successful")
    assert entry.data["password"] == password
    assert [call.args for call in reload.call_args_list] == [(entry.entry_id,)]
    assert "update listener" not in caplog.text


@pytest.mark.parametrize("running", [True, False], ids=["en marche", "en attente du robot"])
async def test_robot_added_again_at_a_new_address_reloads_once(hass, caplog, running):
    with _known_robot(hass, running=running, data={**ACCOUNT, **ROBOT}) as (entry, reload):
        flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        await hass.config_entries.flow.async_configure(flow["flow_id"], {"configuration_type": "local"})
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"host": "192.0.2.99", "token": ROBOT["token"]})
        await hass.async_block_till_done()
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "already_configured")
    assert entry.data["host"] == "192.0.2.99"
    assert [call.args for call in reload.call_args_list] == [(entry.entry_id,)]
    assert "update listener" not in caplog.text


async def test_robot_added_without_dreame_vacuum(hass):
    """Ajout complet jusqu'à l'entrée créée (adresse et jeton, robot simulé) : connexion, options,
    puis création directe, sans le formulaire de clé de la carte payante (non reprise). La liste des
    modèles (un fichier de 320 Ko) est lue une fois, hors de la boucle d'événements."""
    loop, in_loop, load = threading.get_ident(), [], flow_base.load_device_info

    def spied():
        in_loop.append(threading.get_ident() == loop)
        return load()

    protocol = MagicMock(cloud=None)
    protocol.connect.return_value = {"mac": "AA:BB:CC:DD:EE:01", "model": "dreame.vacuum.p2028"}
    p1, p2, p3 = _patch_setup()
    connects = patch.object(flow_base, "DreameVacuumProtocol", return_value=protocol)
    with p1, p2, p3, connects, patch.object(flow_base, "load_device_info", spied):
        flow = hass.config_entries.flow
        result = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await flow.async_configure(result["flow_id"], {"configuration_type": "local"})
        assert result["step_id"] == "local", result
        pasted = f" {'0' * 32}\n"  # Copié avec une espace et un retour à la ligne
        result = await flow.async_configure(result["flow_id"], {"host": "192.0.2.10", "token": pasted})
        assert result["step_id"] == "options", result
        assert in_loop == [False]
        result = await flow.async_configure(result["flow_id"], result["data_schema"]({"name": "Robot"}))
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    assert result["title"] == "Robot"
    assert result["result"].unique_id == "aa:bb:cc:dd:ee:01"
    assert [result["data"][key] for key in ("host", "token", "mac")] == ["192.0.2.10", "0" * 32, "AA:BB:CC:DD:EE:01"]
    # Réglages choisis gardés avec la version du pilote (sinon conversion au premier démarrage).
    assert result["options"]["version"] == flow_base.VERSION
    assert set(result["options"]) == {
        "notify", "color_scheme", "icon_set", "hidden_map_objects", "square", "low_resolution", "prefer_cloud", "version",
    }


@pytest.mark.parametrize("username", ["moi@example.com", None])
async def test_settings_of_a_robot_are_changed_without_losing_the_others(hass, username):
    """Bouton « Configurer » : les réglages choisis s'ajoutent à ceux déjà enregistrés. Robot
    ajouté sans compte : pas de carte, donc seulement les notifications."""
    saved = {
        "notify": ["warning"], "color_scheme": "Dreame Light", "icon_set": "Dreame", "hidden_map_objects": ["icon"],
        "square": False, "low_resolution": False, "prefer_cloud": True, "version": flow_base.VERSION,
    }
    entry = MockConfigEntry(domain=DOMAIN, data={"username": username, "account_type": "mi"}, options=saved)
    entry.add_to_hass(hass)
    map_fields = {"color_scheme", "icon_set", "hidden_map_objects", "square", "low_resolution", "prefer_cloud"}
    chosen = {"notify": ["error"], **({"square": True} if username else {})}
    p1, p2, p3 = _patch_setup()
    with p1, p2, p3:
        options = hass.config_entries.options
        result = await options.async_init(entry.entry_id)
        assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "init")
        assert {str(key) for key in result["data_schema"].schema} == {"notify"} | (map_fields if username else set())
        result = await options.async_configure(result["flow_id"], result["data_schema"](chosen))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert dict(entry.options) == {**saved, **chosen}
