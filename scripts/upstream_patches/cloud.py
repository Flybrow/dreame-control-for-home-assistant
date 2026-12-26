"""Protocole cloud amont : serveur MQTT de Dreame, délais, chaînes en clair."""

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
    """Adresse du serveur MQTT (v2.0.5) : l'amont la demande au DNS HTTP qu'utilise l'appli
    Dreamehome (Dreame peut ainsi déplacer son serveur), puis la garde. Deux compléments :
    - une adresse locale donnée par le DNS du réseau (cloud local, réécriture Pi-hole ou
      AdGuard, VPN) reste prioritaire, l'amont la contournait (Tasshack/dreame-vacuum#2027).
      Elle peut porter sur ce nouveau nom ou sur celui que donne le cloud, le seul utilisé
      jusqu'à la v2.0.3 ;
    - adresse qui ne répond plus (serveur déplacé) : le DNS du réseau prend le relais, au lieu
      de tentatives sans fin sur la même adresse jusqu'au rechargement de l'intégration.
    L'identité du serveur ne dépend pas de l'adresse : son certificat est toujours vérifié."""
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
        "protocol.py",
    )
    t = replace_once(t, "import hashlib\n", "import hashlib\nimport ipaddress\n", "protocol.py")
    t = replace_once(
        t,
        '                            host_name = f"{self._strings[91]}{self._region or self._country}{self._strings[0]}"\n',
        '                            host_name = f"{self._strings[91]}{self._region or self._country}{self._strings[0]}"\n'
        "                            if _set_by_local_dns(host[0]):\n"
        "                                host_name = host[0]\n",
        "protocol.py",
    )
    t = replace_once(
        t,
        "                                response = requests.get(\n"
        '                                    f"https://{s[92]}{s[95]}",\n',
        "                                response = not _set_by_local_dns(host_name) and requests.get(\n"
        '                                    f"https://{s[92]}{s[95]}",\n',
        "protocol.py",
    )
    t = replace_once(
        t,
        "                                if response.status_code == 200:\n"
        "                                    for answer in reversed(response.json().get(s[102], [])):\n",
        "                                if response and response.status_code == 200:\n"
        "                                    for answer in reversed(response.json().get(s[102], [])):\n",
        "protocol.py",
    )
    return replace_once(
        t,
        "            return DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket(\n"
        '                getattr(self, "_resolved_ip", None) or self._host,\n'
        "                int(self._port),\n"
        "                self._host,\n"
        '                getattr(self, "_connect_timeout", 15) or 15,\n'
        "                self._userdata._strings,\n"
        "                private_ca=True,\n"
        "            ).connect()\n",
        "            def connect(address):\n"
        "                return DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket(\n"
        "                    address,\n"
        "                    int(self._port),\n"
        "                    self._host,\n"
        '                    getattr(self, "_connect_timeout", 15) or 15,\n'
        "                    self._userdata._strings,\n"
        "                    private_ca=True,\n"
        "                ).connect()\n"
        "\n"
        '            resolved = getattr(self, "_resolved_ip", None)\n'
        "            if resolved:\n"
        "                try:\n"
        "                    return connect(resolved)\n"
        "                except OSError as ex:\n"
        '                    _LOGGER.debug("Device client: no answer from %s (%s), using the system DNS", resolved, ex)\n'
        "            return connect(self._host)\n",
        "protocol.py",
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


def patch_protocol() -> None:
    def fn(t: str) -> str:
        for change in (
            check_broker_name, broker_address, handshake_limits, captcha_timeout, xiaomi_outage, plain_strings,
        ):
            t = change(t)
        return t

    edit(WORK / "dreame" / "protocol.py", fn)
