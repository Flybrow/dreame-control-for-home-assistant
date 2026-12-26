"""Comptes Dreame / Mova : serveur MQTT et relève au repos (code amont patché par la synchro).

Le D10 Plus de développement passe par un compte Xiaomi : ces chemins ne sont exercés que par les
vraies méthodes amont, sur un protocole simulé.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from custom_components.dreame_control.dreame import device as device_module, protocol
from custom_components.dreame_control.dreame.device import DreameVacuumDevice
from custom_components.dreame_control.dreame.types import (
    DreameVacuumChargingStatus,
    DreameVacuumProperty as P,
    DreameVacuumState,
    DreameVacuumStatus,
    DreameVacuumTaskStatus,
)

Cloud = protocol.DreameVacuumDreameHomeCloudProtocol
BROKER = "app.mt.eu.iot.dreame.tech"
APP_ANSWER = SimpleNamespace(
    status_code=200, json=lambda: {"Answer": [{"type": 5, "data": "nlb.example."}, {"type": 1, "data": "47.0.0.1"}]}
)


@pytest.mark.parametrize(
    ("system_dns", "app_lookup", "lookups", "address"),
    [
        # Cas courant : adresse donnée par la recherche de l'appli.
        ([BROKER, "47.0.0.9"], [APP_ANSWER], 1, "47.0.0.1"),
        # Nom absent du DNS du réseau : idem.
        (OSError("inconnu"), [APP_ANSWER], 1, "47.0.0.1"),
        # Cloud local, réécriture Pi-hole / AdGuard : le réseau décide, aucune requête extérieure.
        ([BROKER, "192.168.1.10"], [APP_ANSWER], 0, None),
        ([BROKER, "0.0.0.0"], [APP_ANSWER], 0, None),
        ([BROKER, "100.64.0.7"], [APP_ANSWER], 0, None),  # réseau privé virtuel (Tailscale)
        # Recherche de l'appli en échec : DNS du réseau.
        ([BROKER, "47.0.0.9"], [OSError("bloqué")], 1, None),
        ([BROKER, "47.0.0.9"], [SimpleNamespace(status_code=500)], 1, None),
    ],
)
def test_broker_address_respects_the_local_network(system_dns, app_lookup, lookups, address):
    cloud = Cloud("user", "password", "dreame", "eu", did="1")
    cloud._host = "10000.mt.eu.iot.dreame.tech:19973"  # donnée par le cloud, plus utilisée que pour le port
    cloud._logged_in, cloud._uuid, cloud._key = True, "1", "clé"
    cloud._strings = list(protocol.DREAME_STRINGS)  # comme après la connexion au compte
    cloud._client_thread = object()  # pas de fil d'exécution
    resolver = {"side_effect": system_dns} if isinstance(system_dns, OSError) else {
        "return_value": [(2, 1, 6, "", (system_dns[1], 0))]
    }
    with (
        patch.object(cloud, "get_device_info", return_value={"did": "1"}),
        patch.object(Cloud.DreameClient, "connect") as connect,
        patch.object(Cloud.DreameClient, "loop_start"),
        patch.object(protocol.socket, "getaddrinfo", **resolver),
        patch.object(protocol.requests, "get", side_effect=app_lookup) as lookup,
    ):
        assert cloud.connect(lambda message: None)
    # Toujours le nom du serveur (vérifié par son certificat), jamais l'adresse seule.
    connect.assert_called_once_with(BROKER, port=19973, keepalive=60)
    assert lookup.call_count == lookups
    assert cloud._client._resolved_ip == address


@pytest.mark.parametrize(
    ("resolved", "dead", "expected"),
    [
        ("47.0.0.1", (), ["47.0.0.1"]),
        # Serveur déplacé depuis la connexion : le DNS du réseau prend le relais.
        ("47.0.0.1", ("47.0.0.1",), ["47.0.0.1", BROKER]),
        (None, (), [BROKER]),
    ],
)
def test_broker_that_moved_is_found_again(resolved, dead, expected):
    tried = []

    class FakeSocket:
        def __init__(self, host, port, server_name, timeout, strings, private_ca=False):
            # Le certificat est contrôlé sur le nom, quelle que soit l'adresse essayée.
            assert (port, server_name, private_ca) == (19973, BROKER, True)
            self.host = host

        def connect(self):
            tried.append(self.host)
            if self.host in dead:
                raise TimeoutError("pas de réponse")
            return self

    client = Cloud.DreameClient(protocol.paho.mqtt.client.CallbackAPIVersion.VERSION1, "id", userdata=SimpleNamespace(_strings=[]))
    client._host, client._port, client._resolved_ip = BROKER, 19973, resolved
    with patch.object(Cloud, "DreameTLSSocket", FakeSocket):
        assert client._create_socket_connection().host == expected[-1]
    assert tried == expected


def test_broker_that_never_answers_is_an_error():
    client = Cloud.DreameClient(protocol.paho.mqtt.client.CallbackAPIVersion.VERSION1, "id", userdata=SimpleNamespace(_strings=[]))
    client._host, client._port, client._resolved_ip = BROKER, 19973, "47.0.0.1"
    failing = MagicMock()
    failing.return_value.connect.side_effect = TimeoutError("pas de réponse")
    with patch.object(Cloud, "DreameTLSSocket", failing), pytest.raises(TimeoutError):
        client._create_socket_connection()
    assert failing.call_count == 2


def _reads_in_one_hour(prepare=lambda device: None, **values):
    """Lectures du cloud en une heure de cycles de 10 s, robot dans l'état donné."""
    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
    device._protocol = MagicMock(cloud=None, dreame_cloud=True, prefer_cloud=True, connected=True)
    device.schedule_update = MagicMock()
    device._handle_properties([{"did": P[name].value, "code": 0, "value": value.value} for name, value in values.items()])
    reads = []
    device._request_properties = lambda properties=None: reads.append(properties) or True
    prepare(device)
    clock = [1_800_000_000.0]
    with (
        patch.object(DreameVacuumDevice, "cloud_connected", True),
        patch.object(device_module.time, "time", lambda: clock[0]),
        patch.object(device_module.time, "monotonic", lambda: clock[0]),
    ):
        for _ in range(360):
            clock[0] += 10
            device.update()
    return reads


ASLEEP = {
    "STATUS": DreameVacuumStatus.SLEEPING,
    "STATE": DreameVacuumState.CHARGING_COMPLETED,
    "CHARGING_STATUS": DreameVacuumChargingStatus.CHARGING_COMPLETED,
    "TASK_STATUS": DreameVacuumTaskStatus.COMPLETED,
}


def test_resting_robot_is_read_once_a_minute():
    # v2.0.5 brute : 360 lectures par heure d'un robot endormi à sa base.
    reads = _reads_in_one_hour(**ASLEEP)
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
