"""Client TLS des comptes Dreame (code amont patché par la synchro) face à de vrais serveurs locaux."""

import datetime
import itertools
import os
import socket
import ssl
import struct
import threading
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

from custom_components.dreame_control.dreame import protocol

TLS = protocol.DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket
STRINGS = list(protocol.DREAME_STRINGS)
NAME = "app.mt.eu.iot.dreame.tech"
PEM = serialization.Encoding.PEM
# Serveurs sur 127.0.0.1, seule adresse que les tests peuvent joindre.
pytestmark = pytest.mark.usefixtures("socket_enabled")


def _certificate(name, names=(), signer=None):
    """Certificat et sa clé : autorité si `signer` est absent, sinon serveur signé par elle."""
    key = ec.generate_private_key(ec.SECP256R1())
    now = datetime.datetime.now(datetime.UTC)
    subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
    builder = (
        x509.CertificateBuilder(subject_name=subject, issuer_name=signer[0].subject if signer else subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=signer is None, path_length=None), critical=True)
    )
    if names:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), critical=False)
    return builder.sign(signer[1] if signer else key, hashes.SHA256()), key


def _serve(tmp_path, certificate, version):
    """Serveur TLS de Python ; rend son port, ce qu'il reçoit en clair, et son fil."""
    cert, key = certificate
    pem = tmp_path / "server.pem"
    private = key.private_bytes(PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    pem.write_bytes(cert.public_bytes(PEM) + private)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(pem)
    context.minimum_version = context.maximum_version = version
    server, received = socket.create_server(("127.0.0.1", 0)), []

    def run():
        with server:
            connection, _ = server.accept()
            try:
                with context.wrap_socket(connection, server_side=True) as tls:
                    tls.settimeout(5)
                    data = tls.recv(100)
                    received.append(data)
                    tls.sendall(data.upper())
            except OSError:  # refusé par le client
                pass

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return server.getsockname()[1], received, thread


@pytest.mark.parametrize("version", [ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3])
@pytest.mark.parametrize(
    ("names", "known_authority", "accepted"),
    [
        ([NAME], True, True),
        (["*.mt.eu.iot.dreame.tech"], True, True),
        (["robot-123.example"], True, False),  # même autorité, autre nom : l'amont l'acceptait
        ([], True, False),
        ([NAME], False, False),
    ],
)
def test_only_the_named_server_gets_the_data(tmp_path, version, names, known_authority, accepted):
    authority = _certificate("Autorité")
    port, received, thread = _serve(tmp_path, _certificate("serveur", names, authority), version)
    root = (authority if known_authority else _certificate("Autre autorité"))[0].public_bytes(PEM)
    with patch.object(protocol, "DREAME_CLIENT_ROOT_CA", root):
        client = TLS("127.0.0.1", port, NAME, 10, STRINGS, private_ca=True)
        if accepted:
            client.connect().sendall(b"bonjour")
            assert client.recv(100) == b"BONJOUR"
        else:
            with pytest.raises(ConnectionError, match="certificate verify failed"):
                client.connect()
    client._sock.close()
    thread.join(5)
    assert received == ([b"bonjour"] if accepted else [])


def _record(kind, body):
    return bytes([kind]) + b"\x03\x03" + struct.pack("!H", len(body)) + body


class Server:
    """Serveur TLS écrit à la main, sur la boucle locale : `script(connexion)` après le bonjour."""

    def __init__(self, script):
        self.socket = socket.create_server(("127.0.0.1", 0))
        self.port = self.socket.getsockname()[1]
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, args=(script,), daemon=True)

    def _run(self, script):
        connection, _ = self.socket.accept()
        with connection:
            try:
                head = connection.recv(5, socket.MSG_WAITALL)
                connection.recv(struct.unpack("!H", head[3:])[0], socket.MSG_WAITALL)
                script(self, connection)
            except OSError:  # le client a raccroché
                pass

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.socket.close()
        self.thread.join(5)


def _connect(server, timeout):
    """Résultat de la connexion, ou None si elle dure encore après 10 délais."""
    result = []

    def client():
        connection = TLS("127.0.0.1", server.port, NAME, timeout, STRINGS)
        try:
            connection.connect()
        except OSError as ex:
            result.append(str(ex))
        finally:
            connection._sock.close()

    thread = threading.Thread(target=client, daemon=True)
    thread.start()
    thread.join(10 * timeout)
    finished = not thread.is_alive()
    server.stop.set()
    thread.join(5)
    return result[0] if finished else None


def test_handshake_dripped_forever_is_cut():
    def drip(server, connection):
        while not server.stop.wait(0.1):
            connection.sendall(_record(20, b"\x01"))  # message sans effet, toujours dans les délais

    with Server(drip) as server:
        assert _connect(server, 0.4) in ("TLS handshake too long", "timed out")


def test_handshake_size_is_bounded():
    sent = []

    def flood(server, connection):
        hello = b"\x03\x03" + os.urandom(32) + b"\x00" + b"\xc0\x2f\x00" + b"\x00\x00"
        connection.sendall(_record(22, b"\x02" + struct.pack("!I", len(hello))[1:] + hello))
        for _ in range(512):  # 32 Mo de messages inconnus
            connection.sendall(_record(22, b"\x16\x00\xff\xf0" + b"\x00" * 0xFFF0))
            sent.append(1)

    with Server(flood) as server:
        assert _connect(server, 3) == "TLS handshake too long"
    assert len(sent) < 512


def test_normal_timeout_after_a_slow_handshake(tmp_path):
    """Poignée de main lente (il reste 1 s sur les 30 permises) : la suite garde le délai normal, sinon
    un cloud un peu lent à répondre serait donné pour perdu."""
    authority = _certificate("Autorité")
    port, received, thread = _serve(tmp_path, _certificate("serveur", [NAME], authority), ssl.TLSVersion.TLSv1_3)
    clock = itertools.chain([0], itertools.repeat(29))
    with (
        patch.object(protocol, "DREAME_CLIENT_ROOT_CA", authority[0].public_bytes(PEM)),
        patch.object(protocol, "time", SimpleNamespace(monotonic=lambda: next(clock))),
    ):
        client = TLS("127.0.0.1", port, NAME, 10, STRINGS, private_ca=True)
        client.connect()
        assert client._sock.gettimeout() == 10
        client.sendall(b"bonjour")
        assert client.recv(100) == b"BONJOUR"
    client._sock.close()
    thread.join(5)
    assert received == [b"bonjour"]


def test_sha1_signature_is_refused():
    key, data = rsa.generate_private_key(65537, 2048), b"negociation"
    TLS._verify_signature(key.public_key(), 0x0401, key.sign(data, padding.PKCS1v15(), hashes.SHA256()), data)
    with pytest.raises(ConnectionError, match="signature"):
        TLS._verify_signature(key.public_key(), 0x0201, key.sign(data, padding.PKCS1v15(), hashes.SHA1()), data)
