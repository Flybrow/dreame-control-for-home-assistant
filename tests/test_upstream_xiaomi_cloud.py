"""Compte Xiaomi : panne passagère du serveur, session refusée, liste d'appareils muette.

Vrai client Xiaomi et vrai pilote (code amont patché par la synchro) ; seuls les serveurs sont simulés.
"""

import base64
import json
import locale
import warnings
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import requests

from custom_components.dreame_control.dreame import device as device_module, protocol
from custom_components.dreame_control.dreame.device import DreameVacuumDevice

Client = protocol.DreameVacuumMiHomeCloudProtocol
SSECURITY = base64.b64encode(b"0123456789abcdef").decode()
AUTH_KEY = f"service {SSECURITY} 1234 client pass"
MAC, TOKEN = "AA:BB:CC:DD:EE:FF", "0" * 32
ROBOT = {"mac": MAC, "uid": 1, "did": "123", "model": "dreame.vacuum.r2205", "token": TOKEN, "localip": "192.0.2.7"}
OUTAGES = [429, 500, 503]


class Xiaomi:
    """Serveurs Xiaomi : `api` et `steps` (étapes 1 à 3 de la connexion) donnent leur code HTTP
    (None : aucune réponse)."""

    def __init__(self):
        self.api = 200
        self.steps = {1: 200, 2: 200, 3: 200}
        self.expired = False  # session refusée (code 3) jusqu'à la prochaine connexion
        self.captcha = None  # code HTTP de l'image demandée
        self.robots = [ROBOT]
        self.logins = 0
        self.cookies = MagicMock()

    def close(self):
        pass

    def answer(self, status, body="", cookies=()):
        if status is None:
            raise requests.ConnectionError("injoignable")
        if status != 200:
            return SimpleNamespace(status_code=status, text="Service Unavailable", content=b"", cookies=[])
        text = body if isinstance(body, str) else "&&&START&&&" + json.dumps(body)
        return SimpleNamespace(status_code=200, text=text, content=b"image", cookies=cookies)

    def post(self, url, data=None, **_):
        if "serviceLoginAuth2" in url:
            if self.captcha:
                return self.answer(self.steps[2], {"captchaUrl": "/pass/getCode"})
            return self.answer(self.steps[2], {"location": "https://sts/", "ssecurity": SSECURITY, "userId": 1234})
        body = {"code": 3, "message": "auth err"} if self.expired else {"code": 0, "result": self.result(url)}
        key = Client.signed_nonce(SimpleNamespace(_ssecurity=SSECURITY), data["_nonce"])
        clear = base64.b64encode(json.dumps(body).encode()).decode()
        return self.answer(self.api, base64.b64encode(Client.decrypt_rc4(key, clear)).decode())

    def result(self, url):
        if "/rpc/" in url:
            return [{"did": "1", "code": 0, "value": 13}]
        if "gethome" in url:
            return {"homelist": [{"id": "1"}]}
        return {"device_info": self.robots, "list": self.robots}

    def get(self, url, **_):
        if "getCode" in url:
            return self.answer(self.captcha, "", [SimpleNamespace(name="ick", value="1", domain="")])
        if "serviceLogin?" in url:
            self.logins += 1
            return self.answer(self.steps[1], {"code": 70016, "_sign": "s"})
        answer = self.answer(self.steps[3], "ok", [SimpleNamespace(name="serviceToken", value="new", domain="")])
        self.expired = self.expired and answer.status_code != 200
        return answer


@pytest.fixture
def xiaomi():
    server = Xiaomi()
    with patch.object(protocol.requests, "session", lambda: server):
        yield server


@pytest.fixture
def client(xiaomi):
    client = Client("user", "secret", "de", AUTH_KEY, "123")
    assert client.login() and not xiaomi.logins  # session encore valable : pas de connexion
    yield client
    sender = client._thread
    client.disconnect()
    if sender:
        sender.join(5)


@pytest.mark.parametrize("status", OUTAGES)
def test_server_errors_do_not_end_the_session(xiaomi, client, status):
    # Avant : quelques secondes d'erreur, et la carte restait figée jusqu'au rechargement.
    xiaomi.api = status
    assert client.send("get_properties", []) is None
    replies = []
    client.send_async(replies.append, "get_properties", [], 0)
    client._queue.join()
    assert replies == [None]
    assert client.logged_in and not client.auth_failed
    xiaomi.api = 200
    assert client.send("get_properties", [])


@pytest.mark.parametrize("refusal", [{"api": 401}, {"api": 403}, {"expired": True}])
def test_refused_session_is_still_noticed(xiaomi, client, refusal):
    for name, value in refusal.items():
        setattr(xiaomi, name, value)
    assert client.send("get_properties", []) is None
    assert not client.logged_in and client.auth_failed


@pytest.mark.parametrize("step", [1, 2, 3])
@pytest.mark.parametrize(("status", "refused"), [(429, False), (500, False), (503, False), (400, True), (403, True)])
def test_only_a_refusal_asks_for_the_password(xiaomi, step, status, refused):
    # Avant : une panne des serveurs de connexion arrêtait l'intégration et redemandait le mot de passe.
    client = Client("user", "secret", "de")
    xiaomi.steps[step] = status
    assert not client.login()
    assert client.auth_failed is refused
    xiaomi.steps[step] = 200
    assert client.login() and not client.auth_failed


@pytest.mark.parametrize("image", [200, 503])
def test_requested_captcha_is_a_refusal(xiaomi, image):
    client = Client("user", "secret", "de")
    xiaomi.captcha = image
    assert not client.login() and client.auth_failed


def test_login_server_out_of_reach_is_not_a_refusal(xiaomi, client):
    xiaomi.expired = True
    client.send("get_properties", [])
    assert client.auth_failed  # la session, pas les identifiants
    xiaomi.steps[1] = None
    assert not client.login() and not client.auth_failed


@pytest.fixture
def device(xiaomi):
    """Robot joint sur le réseau local, carte lue dans le cloud Xiaomi (cas du D10 Plus)."""
    device = DreameVacuumDevice("Robot", "192.0.2.7", TOKEN, MAC, "user", "secret", "de", False, "mi", "123", AUTH_KEY)
    device._map_manager = MagicMock(selected_map=None)
    device.schedule_update = MagicMock()
    device.connect_cloud()
    device._ready = True
    device._protocol.device._discovered = True
    device.connect_device = lambda: setattr(device._protocol.device, "_discovered", True)  # il répond toujours
    device._request_properties = MagicMock()
    return device


def _run(device, seconds, step=5):
    """`seconds` de relevés du pilote, un toutes les `step` secondes."""
    clock = [getattr(device, "clock", 1000.0)]
    with patch.object(device_module.time, "monotonic", lambda: clock[0]):
        for _ in range(int(seconds / step)):
            clock[0] += step
            device.update()
    device.clock = clock[0]


def test_refused_session_is_renewed_while_the_cloud_answers(xiaomi, device):
    # Avant : le compte restait déconnecté pour toujours, la carte figée.
    xiaomi.expired = True
    device._protocol.cloud.send("get_properties", [])
    assert not device._protocol.cloud.logged_in and device.cloud_connected
    device._map_manager.reset_mock()
    _run(device, 5)
    assert device._protocol.cloud.logged_in and not device.auth_failed
    device._map_manager.schedule_update.assert_called_once_with(5)  # la carte repart
    assert xiaomi.logins == 1


def test_failed_logins_are_a_minute_apart(xiaomi, device):
    xiaomi.expired = True
    xiaomi.steps[1] = 503
    device._protocol.cloud.send("get_properties", [])
    _run(device, 600)
    assert 9 <= xiaomi.logins <= 11
    assert not device.auth_failed  # l'intégration continue, robot piloté sur le réseau local
    xiaomi.steps[1] = 200
    _run(device, 60)
    assert device._protocol.cloud.logged_in


def test_refused_credentials_are_reported_and_no_longer_sent(xiaomi, device):
    # Mot de passe changé, vérification redemandée : le robot répond toujours sur le réseau local, et
    # Xiaomi n'est plus sollicité avant la reconnexion demandée à l'utilisateur.
    xiaomi.expired = True
    xiaomi.steps[1] = 403
    device._protocol.cloud.send("get_properties", [])
    _run(device, 600)
    assert device.auth_failed and device.device_connected
    assert xiaomi.logins == 1


@pytest.mark.parametrize("robots", [[], [{**ROBOT, "mac": "00:00:00:00:00:00"}], [{**ROBOT, "localip": ""}]])
def test_missing_device_list_keeps_the_known_address(xiaomi, device, robots):
    # Avant : adresse remplacée par rien, robot indisponible jusqu'au rechargement.
    local = device._protocol.device
    xiaomi.expired, xiaomi.robots = True, robots
    device._protocol.cloud.send("get_properties", [])
    _run(device, 5)
    assert device._protocol.cloud.logged_in
    assert device._protocol.device is local and (device.host, device.token) == ("192.0.2.7", TOKEN)


def test_new_address_of_the_robot_is_used(xiaomi, device):
    xiaomi.expired, xiaomi.robots = True, [{**ROBOT, "localip": "192.0.2.8"}]
    device._protocol.cloud.send("get_properties", [])
    _run(device, 5)
    assert device.host == "192.0.2.8" and device._protocol.device.ip == "192.0.2.8"


def test_client_uses_nothing_python_is_about_to_remove():
    """Python 3.15 retire `locale.getdefaultlocale` : tous les comptes Xiaomi auraient cessé de marcher."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        client = Client("u", "p", "de")
    assert client._locale == locale.getlocale()[0]
