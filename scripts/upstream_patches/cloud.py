"""Protocole cloud amont : serveur MQTT de Dreame, chiffrement, délais, chaînes en clair."""

from __future__ import annotations

import json
import re

from .tools import WORK, edit, fail, replace_once

# Clés publiques (SHA-256 du SPKI) des serveurs MQTT de Dreame, relevées le 2026-12-14 sur
# 10000.mt.{eu,us,cn,sg,ru,kr}.iot.dreame.tech:19973 (deux certificats, valables jusqu'en 2969),
# identiques le 2026-12-26 sur app.mt.<région>, le serveur de l'appli que l'amont utilise
# depuis la v2.0.4 (leurs certificats portent aussi *.mt.<région>.iot.dreame.tech).
DREAME_BROKER_KEYS = (
    "d2cc0ec42dce1791e397c6e39b28b710fd5e6e1184fee4b992d38ee48b165f5d",
    "b28016476bd01d8d79be7030be6228f74735342abdcc86bed539664c243a4f52",
)


def check_broker_name(t: str) -> str:
    """Serveur MQTT (autorité privée de Dreame) : la chaîne seule ne suffit plus, son
    certificat doit porter le nom du serveur, ou être l'un de ceux des serveurs de Dreame."""
    t = replace_once(
        t,
        "        _store = None\n        _store_lock = Lock()\n",
        "        _store = None\n"
        "        _store_lock = Lock()\n"
        f"        _broker_keys = frozenset({DREAME_BROKER_KEYS!r})\n"
        "\n"
        "        def _private_ca_names_server(self, leaf):\n"
        "            host = (self._sni or \"\").lower().rstrip(\".\")\n"
        "            try:\n"
        "                names = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value\n"
        "                names = names.get_values_for_type(x509.DNSName)\n"
        "            except x509.ExtensionNotFound:\n"
        "                names = []\n"
        "            for name in names:\n"
        "                name = name.lower()\n"
        "                if name == host or (name.startswith(\"*.\") and host.partition(\".\")[2] == name[2:]):\n"
        "                    return True\n"
        "            spki = leaf.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)\n"
        "            return hashlib.sha256(spki).hexdigest() in self._broker_keys\n",
        "protocol.py",
    )
    return replace_once(
        t,
        "                        ).verify_certificate()\n"
        "                        return chain[0].public_key()\n",
        "                        ).verify_certificate()\n"
        "                        if self._private_ca_names_server(chain[0]):\n"
        "                            return chain[0].public_key()\n",
        "protocol.py",
    )


def broker_address(t: str) -> str:
    """Adresse du serveur MQTT : celle que donne le DNS du système.

    L'amont (v2.0.5) la demandait d'abord à un service extérieur, le DNS HTTP d'Alibaba, avec un
    compte et un secret écrits en dur : l'adresse IP du logement partait chez un tiers, le DNS du
    réseau (cloud local, réécriture Pi-hole ou AdGuard) était contourné (Tasshack/dreame-vacuum#2027),
    et l'adresse reçue restait la même après un déplacement du serveur.

    Le nom est celui qu'utilise l'appli ; si le réseau donne une adresse locale à celui qu'annonce le
    cloud, le seul utilisé jusqu'à la v2.0.3 (cloud local), c'est lui qui sert."""
    where = "protocol.py"
    t = replace_once(
        t,
        "from .types import RestartableTimer\n",
        "from .types import RestartableTimer\n"
        "\n"
        "# Adresses d'un relais du réseau vers le vrai serveur (proxy « fake-ip », NAT64 local).\n"
        'RELAYED = [ipaddress.ip_network(network) for network in ("198.18.0.0/15", "64:ff9b:1::/48")]\n'
        "\n\n"
        "def _set_by_local_dns(host: str) -> bool:\n"
        '    """Le DNS du réseau donne à ce nom une adresse non publique (cloud local, réécriture)."""\n'
        "    try:\n"
        "        found = {info[4][0].partition(\"%\")[0] for info in socket.getaddrinfo(host, None)}\n"
        "    except OSError:\n"
        "        return False\n"
        "    found = [ipaddress.ip_address(address) for address in found]\n"
        "    return bool(found) and not any(\n"
        "        address.is_global or any(address in network for network in RELAYED) for address in found\n"
        "    )\n\n",
        where,
    )
    t = replace_once(t, "import hashlib\n", "import hashlib\nimport ipaddress\n", where)
    lookup = re.compile(
        r"                            resolved_ip = None\n"
        r"                            s = self\._strings\n"
        r"                            try:\n"
        r"                                response = requests\.get\(\n"
        r'                                    f"https://\{s\[92\]\}\{s\[95\]\}",\n'
        r"(?:                                .*\n)+"
        r"                            except Exception:\n"
        r"                                pass\n"
        r"                            self\._client\._resolved_ip = resolved_ip\n"
    )
    t, count = lookup.subn(
        "                            if _set_by_local_dns(host[0]):\n"
        "                                host_name = host[0]\n",
        t,
    )
    if count != 1:
        fail(f"recherche de l'adresse du serveur MQTT introuvable dans {where}")
    return replace_once(
        t, '                getattr(self, "_resolved_ip", None) or self._host,\n', "                self._host,\n", where
    )


def broker_only_through_tls(t: str) -> str:
    """Serveur MQTT : le jeton du compte ne part que par notre connexion chiffrée.

    Elle est ouverte par une méthode privée de paho-mqtt que l'amont remplace : renommée dans une
    version suivante, la connexion partirait en clair, sans erreur. paho appelle `on_socket_open`
    (interface publique) juste avant d'envoyer les identifiants : tout autre transport y est refusé."""
    where = "protocol.py"
    t = replace_once(
        t,
        "    @staticmethod\n    def _on_client_connect(client, self, flags, rc):\n",
        "    @staticmethod\n"
        "    def _on_client_socket_open(client, self, sock):\n"
        '        """Appelé avant l\'envoi des identifiants : uniquement à travers TLS."""\n'
        "        if not isinstance(sock, DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket):\n"
        '            raise ConnectionError("Device client: refusing to send credentials without TLS")\n'
        "\n"
        "    @staticmethod\n    def _on_client_connect(client, self, flags, rc):\n",
        where,
    )
    return replace_once(
        t,
        "                            self._client.on_connect = DreameVacuumDreameHomeCloudProtocol._on_client_connect\n",
        "                            self._client.on_socket_open = (\n"
        "                                DreameVacuumDreameHomeCloudProtocol._on_client_socket_open\n"
        "                            )\n"
        "                            self._client.on_connect = DreameVacuumDreameHomeCloudProtocol._on_client_connect\n",
        where,
    )


def left_without_waiting(t: str) -> str:
    """Serveur MQTT quitté sans attendre une connexion en cours. S'il ne répondait pas, le déchargement
    de l'intégration et l'arrêt de Home Assistant étaient bloqués jusqu'à la fin des délais (40 s). Une
    connexion qui aboutit après coup est refermée."""
    where = "protocol.py"
    t = replace_once(
        t,
        "    class DreameClient(Client):\n"
        "        def _create_socket_connection(self):\n"
        "            return DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket(\n",
        "    class DreameClient(Client):\n"
        "        closing = False\n"
        "\n"
        "        def close(self):\n"
        '            """Leave the server; a connection in progress is not waited for."""\n'
        "            self.closing = True\n"
        "            self.disconnect()\n"
        "            stop = Thread(target=self.loop_stop, daemon=True)\n"
        "            stop.start()\n"
        "            stop.join(2)\n"
        "\n"
        "        def _create_socket_connection(self):\n"
        "            sock = DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket(\n",
        where,
    )
    t = replace_once(
        t,
        "                self._userdata._strings,\n"
        "                private_ca=True,\n"
        "            ).connect()\n",
        "                self._userdata._strings,\n"
        "                private_ca=True,\n"
        "            ).connect()\n"
        "            if self.closing:\n"
        "                sock.close()\n"
        '                raise ConnectionError("disconnected meanwhile")\n'
        "            return sock\n",
        where,
    )
    t = replace_once(
        t,
        "        if self._client is not None:\n"
        "            self._client.disconnect()\n"
        "            self._client.loop_stop()\n"
        "            self._client = None\n"
        "            self._client_connected = False\n",
        "        client, self._client = self._client, None\n"
        "        if client is not None:\n"
        "            client.close()\n"
        "            self._client_connected = False\n",
        where,
    )
    return replace_once(
        t,
        '                            _LOGGER.error("Connecting to the device client failed: %s", ex)\n',
        "                            ## Not an error when the robot was left meanwhile\n"
        "                            level = logging.ERROR if self._logged_in else logging.DEBUG\n"
        '                            _LOGGER.log(level, "Connecting to the device client failed: %s", ex)\n',
        where,
    )


def no_sha1(t: str) -> str:
    """Signature du serveur en SHA-1 (TLS 1.2) : refusée, comme dans les navigateurs.

    Elle reste dans la liste proposée, qui est celle de l'appli Android : un serveur peut reconnaître
    l'appli à cette liste. Aucun ne choisit SHA-1 (tous : RSA-PSS SHA-256, relevé le 2026-12-29)."""
    where = "protocol.py"
    t = replace_once(
        t,
        "            sa = b\"\".join(\n                struct.pack(\"!H\", x) for x in [0x0403,",
        "            ## Same list as the Dreame app. SHA-1 (0x0201) is only named: _verify_signature refuses it\n"
        "            sa = b\"\".join(\n                struct.pack(\"!H\", x) for x in [0x0403,",
        where,
    )
    t = replace_once(
        t, "                elif scheme in (0x0201, 0x0401, 0x0501, 0x0601):\n",
        "                elif scheme in (0x0401, 0x0501, 0x0601):\n", where,
    )
    return replace_once(
        t, "h = {2: hashes.SHA1, 4: hashes.SHA256, 5: hashes.SHA384, 6: hashes.SHA512}[scheme >> 8]()",
        "h = {4: hashes.SHA256, 5: hashes.SHA384, 6: hashes.SHA512}[scheme >> 8]()", where,
    )


def private_authority(t: str) -> str:
    """L'autorité embarquée se présente comme celle de GlobalSign : dire ce qu'elle est."""
    return replace_once(
        t,
        'DREAME_CLIENT_ROOT_CA: Final = b"""-----BEGIN CERTIFICATE-----\n',
        "# Autorité privée des serveurs MQTT de Dreame, celle que contient l'appli. Autosignée (1969-2969) :\n"
        "# malgré son nom, ce n'est pas celle de GlobalSign. Elle ne sert que pour ces serveurs, dont le\n"
        "# certificat doit en plus porter le nom (_private_ca_names_server).\n"
        'DREAME_CLIENT_ROOT_CA: Final = b"""-----BEGIN CERTIFICATE-----\n',
        "protocol.py",
    )


def explained_client(t: str) -> str:
    """Pourquoi un client TLS et un message MQTT écrits à la main, là où ils sont. La raison est celle que donne
    l'auteur du pilote (Tasshack/dreame-vacuum#1918) ; vérifié le 2026-12-29 : les serveurs acceptent encore la
    négociation habituelle de Python."""
    where = "protocol.py"
    t = replace_once(
        t,
        "    class DreameTLSSocket:\n",
        "    class DreameTLSSocket:\n"
        '        """TLS 1.2 and 1.3 client that opens the connection like the Dreame app does.\n'
        "\n"
        "        The current app uses BoringSSL, and its servers can recognize it by its ClientHello; the older way still\n"
        "        works, only for the old versions of the app. Python's ssl gives no control over that message, hence this\n"
        "        client. The rest is up to the cryptography library, and the server is checked like ssl does: chain and\n"
        "        name (_verify_chain), signature of the handshake (_verify_signature), Finished message.\n"
        '        """\n'
        "\n",
        where,
    )
    return replace_once(
        t,
        "        def _packet_queue(self, command, packet, *args, **kwargs):\n"
        "            if command == 0x10:\n",
        "        def _packet_queue(self, command, packet, *args, **kwargs):\n"
        "            ## CONNECT: the app sets a bit of the flags that paho leaves at 0 (QoS of a will, without a will)\n"
        "            if command == 0x10:\n",
        where,
    )


def captcha_timeout(t: str) -> str:
    """Image du captcha Xiaomi : un délai, comme les autres requêtes (sans lui, un serveur qui ne
    répond pas bloque un fil de l'exécuteur indéfiniment pendant la configuration)."""
    return replace_once(
        t,
        "                            response = session.get(url)\n",
        "                            response = session.get(url, timeout=10)\n",
        "protocol.py",
    )


def handshake_limits(t: str) -> str:
    """Client TLS des comptes Dreame : délai et taille bornés sur toute la négociation.

    Avant l'identification du serveur, seul le délai de chaque lecture était borné : un octet
    par seconde bloquait un fil sans fin, et des messages inconnus étaient tous gardés en
    mémoire. Une négociation réelle tient en deux allers-retours et une vingtaine de Ko."""
    where = "protocol.py"
    t = replace_once(
        t,
        "        def _read_record(self):\n"
        "            while len(self._rbuf) < 5:\n"
        "                d = self._sock.recv(65536)\n"
        "                if not d:\n"
        '                    raise ConnectionError("connection closed during handshake")\n'
        "                self._rbuf += d\n"
        "            ln = (self._rbuf[3] << 8) | self._rbuf[4]\n"
        "            while len(self._rbuf) < 5 + ln:\n"
        "                d = self._sock.recv(65536)\n"
        "                if not d:\n"
        '                    raise ConnectionError("connection closed during handshake")\n'
        "                self._rbuf += d\n",
        "        def _recv_handshake(self):\n"
        "            left = self._handshake_end - time.monotonic()\n"
        "            if left <= 0 or self._handshake_size > 1 << 20:\n"
        '                raise ConnectionError("TLS handshake too long")\n'
        "            self._sock.settimeout(min(left, self._timeout))\n"
        "            d = self._sock.recv(65536)\n"
        "            self._sock.settimeout(self._timeout)\n"
        "            if not d:\n"
        '                raise ConnectionError("connection closed during handshake")\n'
        "            self._handshake_size += len(d)\n"
        "            return d\n"
        "\n"
        "        def _read_record(self):\n"
        "            while len(self._rbuf) < 5:\n"
        "                self._rbuf += self._recv_handshake()\n"
        "            ln = (self._rbuf[3] << 8) | self._rbuf[4]\n"
        "            while len(self._rbuf) < 5 + ln:\n"
        "                self._rbuf += self._recv_handshake()\n",
        where,
    )
    return replace_once(
        t,
        "            self._sock = socket.create_connection((self._host, self._port), timeout=self._timeout)\n",
        "            self._sock = socket.create_connection((self._host, self._port), timeout=self._timeout)\n"
        "            self._handshake_end = time.monotonic() + 3 * self._timeout\n"
        "            self._handshake_size = 0\n",
        where,
    )


def xiaomi_outage(t: str) -> str:
    """Compte Xiaomi : une panne du serveur (5xx) ou trop de demandes (429) n'est ni une session
    perdue, ni un refus d'identifiants.

    L'amont y voyait une session refusée. Quelques secondes d'erreur suffisaient à figer la carte
    jusqu'au rechargement (le compte se croyait déconnecté, sans jamais se reconnecter) ; une
    panne plus longue arrêtait l'intégration et redemandait le mot de passe, alors que le robot
    répondait sur le réseau local. Une coupure du réseau, elle, était déjà bien traitée."""
    where = "protocol.py"
    t = replace_once(
        t,
        "\n\nclass DreameVacuumMiHomeCloudProtocol:\n",
        "\n\ndef _server_side(status: int) -> bool:\n"
        '    """Panne du serveur ou trop de demandes : ni session perdue, ni identifiants refusés."""\n'
        "    return status == 429 or status >= 500\n"
        "\n\nclass DreameVacuumMiHomeCloudProtocol:\n",
        where,
    )
    t = replace_once(
        t,
        "                if http_response is None:\n"
        "                    return True\n",
        "                if http_response is None or _server_side(http_response.status_code):\n"
        "                    return True\n",
        where,
    )
    t = replace_once(
        t,
        "                    return True\n"
        "                self._auth_failed = True\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 1 failed: %s", ex)\n',
        "                    return True\n"
        "                self._auth_failed = not _server_side(response.status_code)\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 1 failed: %s", ex)\n',
        where,
    )
    # Étape 2 : `response` y devient ensuite l'image du captcha, son code ne dit rien du refus.
    t = replace_once(
        t,
        "            if response is not None:\n"
        "                if response.status_code == 200:\n"
        "                    data = self.to_json(response.text)\n"
        '                    location = data.get("location")\n',
        "            if response is not None:\n"
        "                refused = not _server_side(response.status_code)\n"
        "                if response.status_code == 200:\n"
        "                    data = self.to_json(response.text)\n"
        '                    location = data.get("location")\n',
        where,
    )
    t = replace_once(
        t,
        "                self._auth_failed = True\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 2 failed: %s", ex)\n',
        "                self._auth_failed = refused\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 2 failed: %s", ex)\n',
        where,
    )
    t = replace_once(
        t,
        "                    self._auth_failed = True\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 3 failed: %s", ex)\n',
        "                    self._auth_failed = not _server_side(response.status_code)\n"
        "        except Exception as ex:\n"
        '            _LOGGER.debug("Login step 3 failed: %s", ex)\n',
        where,
    )
    # Session refusée, puis réseau coupé pendant la reconnexion : le refus de la session (posé
    # avant) passait pour un refus des identifiants. Le compte Dreame repart déjà de zéro.
    return replace_once(
        t,
        "        self.login_error = None\n"
        "        self.verification_dest = None\n"
        "        if self._session_obj is not None:\n",
        "        self._auth_failed = False\n"
        "        self.login_error = None\n"
        "        self.verification_dest = None\n"
        "        if self._session_obj is not None:\n",
        where,
    )


def plain_strings(t: str) -> str:
    """Chaînes du protocole cloud (adresses, identifiants client de l'appli, en-têtes) en clair :
    l'amont les garde compressées en base64, ce qui les cache à la relecture."""
    import base64
    import zlib

    match = re.search(r"\nDREAME_STRINGS: Final = \(\n(.*?)\n\)\n", t, re.S)
    if not match:
        fail("bloc DREAME_STRINGS absent de protocol.py")
    blob = "".join(re.findall(r'"([^"]*)"', match.group(1)))
    strings = json.loads(zlib.decompress(base64.b64decode(blob), zlib.MAX_WBITS | 32))
    if not isinstance(strings, list) or not all(isinstance(s, str) for s in strings):
        fail("DREAME_STRINGS : liste de textes attendue")
    # Les dernières ne servaient qu'à la recherche de l'adresse du serveur MQTT (broker_address) :
    # le service interrogé, le compte et le secret de l'appli.
    cut = strings.index("223.6.6.6")
    still_used = sorted({int(n) for n in re.findall(r"\b(?:s|_?strings)\[(\d+)\]", t) if int(n) >= cut})
    if still_used:
        fail(f"DREAME_STRINGS : textes {still_used} encore utilisés")
    strings = strings[:cut]
    plain = (
        "\n# Chaînes du protocole cloud (adresses, identifiants client de l'appli, en-têtes), en clair.\n"
        "DREAME_STRINGS: Final = (\n" + "".join(f"    {s!r},\n" for s in strings) + ")\n"
    )
    t = t[: match.start()] + plain + t[match.end() :]
    return replace_once(
        t,
        "self._strings = json.loads(zlib.decompress(base64.b64decode(DREAME_STRINGS), zlib.MAX_WBITS | 32))",
        "self._strings = list(DREAME_STRINGS)",
        "protocol.py",
    )


def language_of_the_system(t: str) -> str:
    """Langue donnée au compte Xiaomi : même valeur, sans la fonction que Python 3.15 retire."""
    return replace_once(t, "locale.getdefaultlocale()[0]", "locale.getlocale()[0]", "dreame/protocol.py")


def patch_protocol() -> None:
    def fn(t: str) -> str:
        for change in (
            private_authority, check_broker_name, no_sha1, broker_address, broker_only_through_tls,
            left_without_waiting, handshake_limits, captcha_timeout, xiaomi_outage, plain_strings,
            language_of_the_system, explained_client,
        ):
            t = change(t)
        return t

    edit(WORK / "dreame" / "protocol.py", fn)
