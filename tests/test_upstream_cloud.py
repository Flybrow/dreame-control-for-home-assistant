"""Comptes Dreame / Mova : serveur MQTT et relève au repos (code amont patché par la synchro).

Le D10 Plus de développement passe par un compte Xiaomi : ces chemins ne sont exercés que par les
vraies méthodes amont, sur un protocole simulé.
"""

import socket
import threading
import time
from itertools import pairwise
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from custom_components.dreame_control.dreame import device as device_module, protocol
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.exceptions import DeviceException
from custom_components.dreame_control.dreame.types import (
    DreameVacuumChargingStatus,
    DreameVacuumProperty as P,
    DreameVacuumState,
    DreameVacuumStatus,
    DreameVacuumTaskStatus,
)
from custom_components.dreame_control.dreame.types import DreameVacuumMapRecoveryStatus as Recovery

Cloud = protocol.DreameVacuumDreameHomeCloudProtocol
BROKER = "app.mt.eu.iot.dreame.tech"  # serveur de l'appli
CLOUD_NAME = "10000.mt.eu.iot.dreame.tech"  # serveur donné par le cloud
PUBLIC, LOCAL = "47.0.0.9", "192.168.1.10"


@pytest.mark.parametrize(
    ("app_name", "cloud_name", "used"),
    [
        (PUBLIC, PUBLIC, BROKER),  # cas courant : le serveur de l'appli
        (None, None, BROKER),  # noms inconnus du DNS du réseau
        # Cloud local, réécriture Pi-hole ou AdGuard, réseau privé virtuel : le DNS du réseau décide.
        (LOCAL, PUBLIC, BROKER),
        ("0.0.0.0", PUBLIC, BROKER),
        # Cloud local réglé sur le nom que donne le cloud, le seul utilisé jusqu'à la v2.0.3.
        (PUBLIC, LOCAL, CLOUD_NAME),
        (PUBLIC, "100.64.0.7", CLOUD_NAME),
        (LOCAL, LOCAL, CLOUD_NAME),
        # Relais vers le vrai serveur (proxy « fake-ip », NAT64 local) : pas un cloud local.
        ("198.18.0.25", "198.18.0.25", BROKER),
        ("64:ff9b:1::2f00:9", "64:ff9b:1::2f00:9", BROKER),
    ],
)
def test_broker_is_the_one_the_network_knows(app_name, cloud_name, used):
    answers = {BROKER: app_name, CLOUD_NAME: cloud_name}

    def dns(host, _port):
        if answers[host] is None:
            raise OSError("inconnu")
        return [(2, 1, 6, "", (answers[host], 0))]

    with patch.object(Cloud.DreameClient, "connect") as connect, patch.object(protocol.socket, "getaddrinfo", dns):
        _connect(f"{CLOUD_NAME}:19973")
    # Toujours le nom du serveur, que son certificat doit porter.
    connect.assert_called_once_with(used, port=19973, keepalive=60)


def _connect(address):
    """Connexion au serveur MQTT ; aucune requête à un service extérieur pour trouver son adresse."""
    cloud = Cloud("user", "password", "dreame", "eu", did="1")
    cloud._host = address
    cloud._logged_in, cloud._uuid, cloud._key = True, "COMPTE", "JETON-DU-COMPTE"
    cloud._strings = list(protocol.DREAME_STRINGS)  # comme après la connexion au compte
    cloud._client_thread = object()  # pas de fil d'exécution
    with (
        patch.object(cloud, "get_device_info", return_value={"did": "1"}),
        patch.object(Cloud.DreameClient, "loop_start"),
        patch.object(protocol.requests, "get") as outside,
    ):
        assert cloud.connect(lambda message: None)
    outside.assert_not_called()
    return cloud._client


@pytest.mark.parametrize("answers", [True, False])
def test_broker_is_reached_by_its_name(answers):
    # Nom cherché à chaque connexion : un serveur déplacé est retrouvé.
    tried = []

    class FakeSocket:
        def __init__(self, host, port, server_name, timeout, strings, private_ca=False):
            tried.append((host, port, server_name, private_ca))

        def connect(self):
            if not answers:
                raise TimeoutError("pas de réponse")
            return self

    client = Cloud.DreameClient(protocol.paho.mqtt.client.CallbackAPIVersion.VERSION1, "id", userdata=SimpleNamespace(_strings=[]))
    client._host, client._port = BROKER, 19973
    with patch.object(Cloud, "DreameTLSSocket", FakeSocket):
        if answers:
            assert isinstance(client._create_socket_connection(), FakeSocket)
        else:
            with pytest.raises(TimeoutError):
                client._create_socket_connection()
    assert tried == [(BROKER, 19973, BROKER, True)]


@pytest.mark.usefixtures("socket_enabled")
def test_account_token_never_leaves_without_tls(caplog):
    """Le chiffrement tient à une méthode privée de paho que le pilote remplace. Si une version
    suivante la renomme, la connexion s'ouvre en clair : rien ne doit partir."""
    received = []

    def listen():
        connection, _ = server.accept()
        with connection:
            connection.settimeout(0.5)
            try:
                received.append(connection.recv(4096))
            except TimeoutError:
                received.append(b"")

    plain = protocol.paho.mqtt.client.Client._create_socket_connection
    with socket.create_server(("127.0.0.1", 0)) as server:
        thread = threading.Thread(target=listen, daemon=True)
        thread.start()
        with patch.object(Cloud.DreameClient, "_create_socket_connection", plain):
            client = _connect(f"127.0.0.1:{server.getsockname()[1]}")
        thread.join(5)
    if client._sock:
        client._sock.close()
    assert received == [b""]
    assert "without TLS" in caplog.text


class SlowServer:
    """Serveur MQTT qui ne répond pas : la connexion attend `answer`."""

    def __init__(self):
        self.asked, self.answer, self.closed = threading.Event(), threading.Event(), threading.Event()

    def __call__(self, *_args, **_kwargs):
        return self

    def connect(self):
        self.asked.set()
        assert self.answer.wait(20)
        return self

    def close(self):
        self.closed.set()


@pytest.mark.usefixtures("socket_enabled")  # paho s'ouvre une paire de sockets internes
def test_robot_is_left_without_waiting_for_a_silent_server():
    """Serveur MQTT muet : le déchargement et l'arrêt de HA attendaient la fin de la connexion (jusqu'à
    40 s). Celle qui aboutit après coup est refermée."""
    server = SlowServer()
    cloud = Cloud("user", "password", "dreame", "eu", did="1")
    cloud._strings = []
    client = Cloud.DreameClient(protocol.paho.mqtt.client.CallbackAPIVersion.VERSION1, "id", userdata=cloud)
    with patch.object(Cloud, "DreameTLSSocket", server):
        client.connect_async("server.invalid", 1883, 60)
        client.loop_start()
        cloud._client, network = client, client._thread
        assert server.asked.wait(5)
        start = time.monotonic()
        cloud.disconnect()
        assert time.monotonic() - start < 5 and cloud._client is None
        server.answer.set()
        assert server.closed.wait(5)
        network.join(5)
    assert not network.is_alive()


def test_robot_left_during_its_first_connection_is_not_an_error(caplog):
    cloud = Cloud("user", "password", "dreame", "eu", did="1")
    cloud._host, cloud._strings = f"{CLOUD_NAME}:19973", list(protocol.DREAME_STRINGS)
    cloud._logged_in, cloud._uuid, cloud._key = True, "COMPTE", "JETON-DU-COMPTE"
    cloud._client_thread = object()  # pas de fil d'exécution
    with (
        patch.object(cloud, "get_device_info", return_value={"did": "1"}),
        patch.object(protocol, "_set_by_local_dns", return_value=False),
        patch.object(Cloud.DreameClient, "connect", lambda *_a, **_k: cloud.disconnect()),
    ):
        cloud.connect(lambda message: None)
    assert [record.message for record in caplog.records if record.levelname in ("WARNING", "ERROR")] == []


@pytest.mark.parametrize("others_answer", [True, False])
def test_first_connection_without_the_detailed_progress(others_answer):
    # Progression détaillée (4.66), demandée à part depuis la v2.0.5 : sans réponse, on s'en passe.
    known = {(2, 1): 13, (4, 1): 6, (4, 7): 0, (3, 1): 80}

    def send(method, parameters=None, retry_count=2, timeout=None):
        if method == "miIO.info":
            return {"model": "dreame.vacuum.r2205", "fw_ver": "4.3.9_1316", "mac": "AA:BB:CC:DD:EE:FF"}
        if not others_answer or any((p["siid"], p["piid"]) == (4, 66) for p in parameters):
            return None  # délai dépassé
        return [
            {**p, "code": 0, "value": known[key]} if (key := (p["siid"], p["piid"])) in known else {**p, "code": -4001}
            for p in parameters
        ]

    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device.schedule_update = MagicMock()
    device._protocol = proto = protocol.DreameVacuumProtocol.__new__(protocol.DreameVacuumProtocol)
    cloud = SimpleNamespace(logged_in=True, connected=True, dreame_cloud=False, device_id="1", send=send)
    proto.__dict__.update(prefer_cloud=True, cloud=None, device_cloud=cloud, device=None, _connected=False)
    proto.__dict__.update(_account_type="mi", _mac=None)
    if others_answer:
        device.connect_device()
        assert device.available and device.device_connected
        assert device.status.battery_level == 80
    else:  # robot injoignable, ou lecture demandée seule : toujours une erreur
        for request in (device.connect_device, lambda: device._request_properties([P.CLEANING_PROGRESS_INFO])):
            with pytest.raises(Exception, match="unreachable"):
                request()
        assert not device.available


@pytest.mark.parametrize("outage", [3, 14, 45])
def test_robot_is_back_soon_after_a_network_outage(outage):
    # Connexion au compte perdue pendant une coupure du réseau : le robot n'est joint que par lui. Une
    # reconnexion manquée le rendait indisponible une minute, même après une coupure de 14 s.
    device = DreameVacuumDevice("Robot", None, None, "AA:BB:CC:DD:EE:FF", "u", "p", "eu", True, "dreame", "1")
    device._map_manager = MagicMock(selected_map=None)
    device.schedule_update = device._request_properties = MagicMock()
    device._ready = device.available = True
    cloud = device._protocol.cloud
    cloud._client_connected = True  # messages en direct : reviennent d'eux-mêmes avec le réseau
    clock = [1000.0]
    network_back = clock[0] + outage
    logins = []

    def login():
        logins.append(clock[0])
        cloud._logged_in = cloud._connected = clock[0] >= network_back

    info = {"model": "dreame.vacuum.r2205", "fw_ver": "1", "mac": "AA:BB:CC:DD:EE:FF"}
    with (
        patch.object(cloud, "login", login),
        patch.object(cloud, "connect", lambda *_: info if cloud.logged_in else None),
        patch.object(cloud, "get_info", return_value=("jeton", "serveur")),
        patch.object(device_module.time, "monotonic", lambda: clock[0]),
    ):
        while not device.device_connected and clock[0] < network_back + 100:
            try:
                device.update()
            except DeviceException:
                clock[0] += 5  # pas du minuteur après un échec
    assert clock[0] - network_back <= 10
    assert all(after - before >= 10 for before, after in pairwise(logins))


def _reads_in_one_hour(prepare=lambda device: None, **values):
    """Lectures du cloud en une heure, robot dans l'état donné, au pas du minuteur (2 à 10 s)."""
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
    device._protocol = MagicMock(cloud=None, dreame_cloud=True, prefer_cloud=True, connected=True)
    device.schedule_update = MagicMock()
    device._handle_properties([{"did": P[name].value, "code": 0, "value": value.value} for name, value in values.items()])
    reads = []
    device._request_properties = lambda properties=None: reads.append(properties) or True
    prepare(device)
    device._last_change = 0
    clock = [1_800_000_000.0]
    end = clock[0] + 3600
    with (
        patch.object(DreameVacuumDevice, "cloud_connected", True),
        patch.object(device_module.time, "time", lambda: clock[0]),
        patch.object(device_module.time, "monotonic", lambda: clock[0]),
    ):
        while clock[0] < end:
            device.update()
            clock[0] += device._update_interval
    return reads


ASLEEP = {
    "STATUS": DreameVacuumStatus.SLEEPING,
    "STATE": DreameVacuumState.CHARGING_COMPLETED,
    "CHARGING_STATUS": DreameVacuumChargingStatus.CHARGING_COMPLETED,
    "TASK_STATUS": DreameVacuumTaskStatus.COMPLETED,
}


WAITING = {
    "STATUS": DreameVacuumStatus.STANDBY,
    "STATE": DreameVacuumState.IDLE,
    "CHARGING_STATUS": DreameVacuumChargingStatus.NOT_CHARGING,
    "TASK_STATUS": DreameVacuumTaskStatus.COMPLETED,
}


@pytest.mark.parametrize(
    ("state", "backup"),
    # Une sauvegarde réussie (3) ou en échec (4) garde ce résultat : rien n'est plus en cours.
    [(ASLEEP, None), (WAITING, None), (ASLEEP, 3), (ASLEEP, 4)],
)
def test_resting_robot_is_read_once_a_minute(state, backup):
    # v2.0.5 brute : 360 lectures par heure d'un robot endormi à sa base, 1200 d'un robot en attente.
    def prepare(device):
        if backup is not None:
            device.data[P.MAP_BACKUP_STATUS.value] = backup

    reads = _reads_in_one_hour(prepare, **state)
    assert 55 <= len(reads) <= 62
    # Un message « départ » perdu est donc toujours rattrapé, en une minute au plus.
    assert all(P.STATUS in read and P.STATE in read for read in reads)


def test_working_robot_and_map_backup_keep_the_upstream_pace():
    cleaning = {
        "STATUS": DreameVacuumStatus.CLEANING,
        "STATE": DreameVacuumState.SWEEPING,
        "CHARGING_STATUS": DreameVacuumChargingStatus.NOT_CHARGING,
        "TASK_STATUS": DreameVacuumTaskStatus.AUTO_CLEANING,
    }
    assert len(_reads_in_one_hour(**cleaning)) >= 360

    def backup(device):
        device.data[P.MAP_BACKUP_STATUS.value] = 2  # sauvegarde de carte en cours

    reads = _reads_in_one_hour(backup, **ASLEEP)
    assert len([read for read in reads if P.MAP_BACKUP_STATUS in read]) >= 360


def test_consumable_reset_is_read_at_once():
    """Filtre changé (compteur remis à zéro) : relu au relevé suivant, sans attendre la minute de repos."""

    def reset(device):
        device._last_resting_poll = 1_800_000_000.0 - 5  # déjà relu il y a 5 s
        device._consumable_change = True

    assert P.FILTER_LEFT in _reads_in_one_hour(reset, **ASLEEP)[0]


@pytest.mark.parametrize("result", [Recovery.SUCCESS, Recovery.FAIL])
def test_resting_robot_is_read_once_a_minute_after_a_restored_map(result):
    """Carte restaurée (ou refusée) : le robot garde ce résultat, rien n'est plus en cours. Il n'est
    pas relu toutes les 10 s jusqu'au redémarrage de HA (même règle que pour une sauvegarde)."""

    def restored(device):
        device.data[P.MAP_RECOVERY_STATUS.value] = result.value

    assert len(_reads_in_one_hour(restored, **ASLEEP)) <= 62
