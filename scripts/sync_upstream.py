"""Synchronise le backend Tasshack/dreame-vacuum (MIT) dans custom_components/dreame_control.

Usage : python scripts/sync_upstream.py [tag]   (défaut : contenu de upstream/VERSION)

Copie l'intégration amont, retire la Dreame Vacuum Card (sous licence séparée),
renomme le domaine et branche notre paquet `control`. Chaque transformation
vérifie que son motif existe : si l'amont change, le script échoue au lieu de
produire une intégration cassée.

Atomique : tout est préparé dans une copie (dossier voisin) ; le dossier de
l'intégration n'est remplacé qu'à la fin, si chaque étape a réussi.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "custom_components" / "dreame_control"
OVERLAY = ROOT / "overlay"
VERSION_FILE = ROOT / "upstream" / "VERSION"
# Commit amont du tag synchronisé : un tag déplacé en amont est détecté.
COMMIT_FILE = ROOT / "upstream" / "COMMIT"
UPSTREAM_REPO = "https://github.com/Tasshack/dreame-vacuum.git"
UPSTREAM_DOMAIN = "dreame_vacuum"
DOMAIN = "dreame_control"

# Copie de travail, remplacée à la fin ; ancienne version gardée le temps de l'échange.
WORK = DEST.parent / f".{DOMAIN}.sync"
OLD = DEST.parent / f".{DOMAIN}.old"

# Contenu attendu de l'intégration amont (premier niveau). Un ajout ou un retrait amont
# (par exemple de nouvelles ressources de la carte payante) arrête la synchro : à examiner
# avant de l'accepter ici.
EXPECTED_UPSTREAM = {
    "__init__.py", "binary_sensor.py", "button.py", "camera.py", "config_flow.py", "const.py",
    "coordinator.py", "diagnostics.py", "dreame", "entity.py", "frontend.py", "manifest.json",
    "number.py", "recorder.py", "select.py", "sensor.py", "services.yaml", "strings.json",
    "switch.py", "time.py", "translations", "vacuum.py",
}

# Fichiers et dossiers qui nous appartiennent : jamais écrasés par la synchro.
OWN = {"control", "config_flow.py", "manifest.json", "brand"}
# Dépendances facultatives propres à Dreame Control (gardées quoi que dise l'amont).
OWN_AFTER_DEPENDENCIES = {"conversation", "lovelace"}


def fail(msg: str) -> None:
    sys.exit(f"[sync] ERREUR : {msg}")


def replace_once(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        fail(f"motif introuvable ou ambigu dans {where} : {old[:60]!r}")
    return text.replace(old, new)


def regex_sub(text: str, pattern: str, repl: str, where: str, min_count: int = 1) -> str:
    new, count = re.subn(pattern, repl, text, flags=re.S)
    if count < min_count:
        fail(f"motif {pattern!r} absent de {where}")
    return new


def edit(path: Path, fn) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(fn(text), encoding="utf-8", newline="\n")


def clone(tag: str, into: Path) -> Path:
    result = subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", tag, UPSTREAM_REPO, str(into)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        fail(f"git clone {tag} a échoué :\n{result.stderr.strip()}")
    return into / "custom_components" / UPSTREAM_DOMAIN


def check_commit(tag: str, repo: Path) -> str:
    """SHA du commit cloné ; refus si le tag déjà synchronisé pointe ailleurs qu'avant."""
    result = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    if result.returncode != 0:
        fail(f"commit amont illisible :\n{result.stderr.strip()}")
    sha = result.stdout.strip()
    known_tag = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else None
    known_sha = COMMIT_FILE.read_text(encoding="utf-8").strip() if COMMIT_FILE.exists() else None
    if known_tag == tag and known_sha and known_sha != sha:
        fail(
            f"le tag {tag} pointe maintenant sur {sha} au lieu de {known_sha} : vérifier l'amont, "
            f"puis supprimer {COMMIT_FILE.relative_to(ROOT)} pour accepter ce commit"
        )
    return sha


# Fichiers texte : fins de ligne normalisées en LF (certains fichiers amont sont en CRLF ;
# sans cela, le résultat dépendrait du système et le contrôle CI de la synchro échouerait).
TEXT_SUFFIXES = {".py", ".json", ".yaml", ".yml", ".md", ".txt"}


CRLF = bytes((13, 10))
LF = bytes((10,))


def lf(data: bytes) -> bytes:
    return data.replace(CRLF, LF)


def normalize_line_endings(root: Path) -> None:
    for path in root.rglob("*"):
        if path.is_file() and (path.suffix in TEXT_SUFFIXES or path.name.startswith("LICENSE")):
            data = path.read_bytes()
            if CRLF in data:
                path.write_bytes(lf(data))


def copy_upstream(src: Path) -> dict:
    found = {item.name for item in src.iterdir() if item.name != "__pycache__"}
    if found != EXPECTED_UPSTREAM:
        fail(
            "contenu amont inattendu : ajoutés "
            f"{sorted(found - EXPECTED_UPSTREAM)}, retirés {sorted(EXPECTED_UPSTREAM - found)}"
        )
    for item in WORK.iterdir():
        if item.name in OWN:
            continue
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    for item in src.iterdir():
        if item.name in OWN and item.name != "manifest.json":
            continue
        if item.name in ("frontend.py", "manifest.json", "strings.json", "__pycache__"):
            continue
        target = WORK / item.name
        shutil.copytree(item, target) if item.is_dir() else shutil.copy2(item, target)
    normalize_line_endings(WORK)
    return json.loads((src / "manifest.json").read_text(encoding="utf-8"))


def patch_const() -> None:
    def fn(t: str) -> str:
        t = replace_once(t, f'DOMAIN = "{UPSTREAM_DOMAIN}"', f'DOMAIN = "{DOMAIN}"', "const.py")
        # Ressources de la Dreame Vacuum Card (licence séparée) : vidées.
        t = regex_sub(t, r"\nFRONTEND: Final = \(\n.*?\n\)\n", '\nFRONTEND: Final = ""\n', "const.py")
        t = regex_sub(t, r"\nDVC: Final = \(\n.*?\n\)\n?", '\nDVC: Final = ""\n', "const.py")
        return t

    edit(WORK / "const.py", fn)


def patch_camera() -> None:
    def fn(t: str) -> str:
        # Vues HTTP sous un préfixe propre : coexistence avec dreame_vacuum.
        t = regex_sub(t, r'"/api/camera_(?!proxy/)', f'"/api/{DOMAIN}/camera_', "camera.py", 11)
        t = regex_sub(t, r'"api:camera:', f'"api:{DOMAIN}:', "camera.py", 7)
        # Une seule inscription des vues, même avec plusieurs appareils.
        t = replace_once(
            t,
            '        camera = hass.data["camera"]\n        hass.http.register_view(CameraDataView(camera))',
            '        camera = hass.data["camera"]\n'
            '        if hass.data.setdefault(DOMAIN + "_views", False):\n'
            "            return\n"
            '        hass.data[DOMAIN + "_views"] = True\n'
            "        hass.http.register_view(CameraDataView(camera))",
            "camera.py",
        )
        return compress_off_loop(t)

    edit(WORK / "camera.py", fn)


def compress_off_loop(t: str) -> str:
    """Réponses des cartes compressées hors de la boucle d'événements (une carte avec ses
    ressources peut dépasser 1 Mo de JSON)."""
    t = replace_once(
        t,
        'PNG_CONTENT_TYPE: Final = "image/png"\n',
        'PNG_CONTENT_TYPE: Final = "image/png"\n'
        "\n\n"
        "def _gzip_text(text: str) -> bytes:\n"
        '    return gzip.compress(text.encode("utf-8"))\n'
        "\n\n"
        "async def _gzip(hass, text: str) -> bytes:\n"
        '    """JSON encodé et compressé dans l\'exécuteur (jamais dans la boucle d\'événements)."""\n'
        "    return await hass.async_add_executor_job(_gzip_text, text)\n",
        "camera.py",
    )
    t = replace_once(
        t,
        "                    else gzip.compress(\n"
        "                        bytes(\n"
        "                            data,\n"
        '                            "utf-8",\n'
        "                        )\n"
        "                    )\n",
        "                    else await _gzip(camera.hass, data)\n",
        "camera.py",
    )
    t = regex_sub(
        t,
        re.escape('gzip.compress(bytes(result, "utf-8"))'),
        "await _gzip(camera.hass, result)",
        "camera.py",
        3,
    )
    # Cartes (réponses authentifiées) : jamais gardées par un cache partagé (proxy inverse).
    t = regex_sub(
        t,
        re.escape('"public, max-age=7776000, immutable"'),
        '"private, max-age=7776000, immutable"',
        "camera.py",
        4,
    )
    # Ressources d'icônes : vue sans authentification qui ne servait qu'à la Dreame Vacuum Card
    # (non reprise) ; plus inscrite (aucun accès anonyme, aucun calcul à la demande).
    return replace_once(
        t,
        "        hass.http.register_view(CameraResourcesView(camera))\n",
        "",
        "camera.py",
    )


def patch_init() -> None:
    def fn(t: str) -> str:
        t = replace_once(
            t,
            '    """Set up the Dreame Vacuum integration."""\n',
            '    """Set up the Dreame Vacuum integration."""\n'
            "    from .control import async_setup_control\n\n"
            "    await async_setup_control(hass)\n",
            "__init__.py",
        )
        t = replace_once(
            t,
            "    entry.async_on_unload(entry.add_update_listener(update_listener))\n",
            "    entry.async_on_unload(entry.add_update_listener(update_listener))\n\n"
            "    from .control import async_setup_entry_control\n\n"
            "    await async_setup_entry_control(hass, entry)\n",
            "__init__.py",
        )
        # Après le déchargement des plateformes : si celui-ci échoue, l'appareil reste complet.
        t = replace_once(
            t,
            "    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):\n",
            "    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):\n"
            "        from .control import async_unload_entry_control\n\n"
            "        async_unload_entry_control(hass, entry)\n",
            "__init__.py",
        )
        # Appareil supprimé : réglages et historique Dreame Control supprimés aussi.
        t = replace_once(
            t,
            '    """Handle removal of a Dreame Vacuum config entry."""\n',
            '    """Handle removal of a Dreame Vacuum config entry."""\n'
            "    from .control import async_remove_entry_control\n\n"
            "    await async_remove_entry_control(hass, entry)\n",
            "__init__.py",
        )
        return t

    edit(WORK / "__init__.py", fn)


def patch_services() -> None:
    # Cibles des actions : nos entités, sinon le sélecteur d'entité de l'éditeur reste vide.
    # Puis nos propres actions (overlay/services.yaml : zones de nettoyage nommées).
    own = (OVERLAY / "services.yaml").read_text(encoding="utf-8")
    edit(
        WORK / "services.yaml",
        lambda t: regex_sub(
            t, rf"(?m)integration: {UPSTREAM_DOMAIN}$", f"integration: {DOMAIN}", "services.yaml", 10
        ).rstrip("\n")
        + "\n"
        + own,
    )


def patch_button() -> None:
    """Un bouton par zone de nettoyage nommée (control/zone_buttons.py)."""

    def fn(t: str) -> str:
        return replace_once(
            t,
            "    if coordinator.device.capability.shortcuts:\n"
            "        update_buttons = partial(async_update_buttons, coordinator, {}, async_add_entities)\n",
            "    from .control.zone_buttons import async_setup_zone_buttons\n\n"
            "    await async_setup_zone_buttons(hass, entry, coordinator, async_add_entities)\n\n"
            "    if coordinator.device.capability.shortcuts:\n"
            "        update_buttons = partial(async_update_buttons, coordinator, {}, async_add_entities)\n",
            "button.py",
        )

    edit(WORK / "button.py", fn)


def patch_sensor() -> None:
    """Prochain nettoyage programmé, pour tous les utilisateurs (control/next_cleaning.py)."""

    def fn(t: str) -> str:
        return replace_once(
            t,
            "    remove_entities(hass, entry, coordinator, \"sensor\", SENSORS)\n"
            "    async_add_entities(\n"
            "        DreameVacuumSensorEntity(coordinator, description)\n"
            "        for description in SENSORS\n"
            "        if description.exists_fn(description, coordinator.device)\n"
            "    )\n",
            "    remove_entities(hass, entry, coordinator, \"sensor\", SENSORS)\n"
            "    async_add_entities(\n"
            "        DreameVacuumSensorEntity(coordinator, description)\n"
            "        for description in SENSORS\n"
            "        if description.exists_fn(description, coordinator.device)\n"
            "    )\n\n"
            "    from .control.next_cleaning import async_setup_next_cleaning_sensor\n\n"
            "    await async_setup_next_cleaning_sensor(hass, entry, coordinator, async_add_entities)\n",
            "sensor.py",
        )

    edit(WORK / "sensor.py", fn)


def patch_vacuum() -> None:
    """Actions destructrices réservées aux administrateurs (control/admin_services.py) : chaque
    action est enregistrée avec `guarded(nom, méthode)`, qui choisit selon la liste."""

    def fn(t: str) -> str:
        t = replace_once(
            t,
            "from .recorder import VACUUM_UNRECORDED_ATTRIBUTES\n",
            "from .recorder import VACUUM_UNRECORDED_ATTRIBUTES\nfrom .control.admin_services import check_admin, guarded\n",
            "vacuum.py",
        )
        # Commande brute (vacuum.send_command) : mêmes droits que vacuum_set_property.
        t = replace_once(
            t,
            '        """Send a command to a vacuum cleaner."""\n'
            '        await self._try_command("Unable to call send_command: %s", self.device.send_command, command, params)\n',
            '        """Send a command to a vacuum cleaner."""\n'
            "        await check_admin(self.hass, self._context)\n"
            '        await self._try_command("Unable to call send_command: %s", self.device.send_command, command, params)\n',
            "vacuum.py",
        )
        total = t.count("platform.async_register_entity_service(")
        new, count = re.subn(
            r'(platform\.async_register_entity_service\(\s*"(\w+)",'
            r"(?:(?!platform\.async_register_entity_service).)*?)"
            r"(DreameVacuum\.\w+\.__name__),",
            r'\1guarded("\2", \3),',
            t,
            flags=re.S,
        )
        if count != total or not count:
            fail(f"vacuum.py : {count} actions sur {total} branchées sur guarded()")
        return new

    edit(WORK / "vacuum.py", fn)


def patch_entity() -> None:
    # Nettoyage du registre au démarrage : l'amont retire les entités qu'il ne connaît pas.
    # Les nôtres (boutons des zones de nettoyage nommées, prochain nettoyage) étaient
    # supprimées puis recréées à chaque démarrage (et perdues si leur recréation échouait).
    edit(
        WORK / "entity.py",
        lambda t: replace_once(
            t,
            '            and "_shortcut_" not in entity_id\n        ):\n',
            '            and "_shortcut_" not in entity_id\n'
            '            and not any(p in (entry.unique_id or "") for p in ("_cleaning_zone_", "_next_cleaning"))\n'
            "        ):\n",
            "entity.py",
        ),
    )


def patch_coordinator() -> None:
    def fn(t: str) -> str:
        # Notification « collecte de poussière non effectuée » : seulement quand l'état y passe
        # pendant que HA tourne. Au démarrage (valeur précédente inconnue), l'état d'un vidage
        # sauté la veille (plage Ne pas déranger) la recréait à chaque redémarrage.
        t = replace_once(
            t,
            "    def _dust_collection_changed(self, previous_value=None) -> None:\n"
            "        if self._device.status.auto_emptying_not_performed:\n",
            "    def _dust_collection_changed(self, previous_value=None) -> None:\n"
            "        if self._device.status.auto_emptying_not_performed and previous_value is not None:\n",
            "coordinator.py",
        )
        # Fin de nettoyage dans la cloche de HA : heure de fin, surface et durée sous le titre
        # (plusieurs « Nettoyage terminé » identiques ne se distinguaient pas) ; pas de
        # notification pour la fausse fin à 0 m² et 0 min du départ (comme sur le téléphone).
        # Une seule annonce par fin : quand le statut et la tâche changent dans le même relevé,
        # l'amont signale la fin deux fois (deux événements, et deux notifications si la seconde
        # change entre les deux). Un nouveau départ réarme l'annonce ; pas le retour à la base mis en
        # pause puis repris, où le robot redonne le nom de son ancienne tâche.
        t = replace_once(
            t,
            "        self._has_warning = False\n        self._has_temporary_map = None\n",
            "        self._has_warning = False\n"
            "        self._completion_announced = False\n"
            "        self._has_temporary_map = None\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "            if self._device.status.cleanup_completed:\n"
            "                self._create_persistent_notification(\n"
            "                    f\"### {self._localize_notification('cleanup_completed')}\", NOTIFICATION_ID_CLEANUP_COMPLETED\n"
            "                )\n",
            "            completed = self._device.status.cleanup_completed\n"
            "            announced = self._completion_announced\n"
            "            if announced and (completed or self._device.status.status.name in (\"BACK_HOME\", \"PAUSED\")):\n"
            "                return\n"
            "            self._completion_announced = completed\n"
            "            if completed:\n"
            "                from homeassistant.util import dt as dt_util\n"
            "\n"
            "                from .control.task_summary import finished_line, is_false_start\n"
            "\n"
            "                job = self._device.status.job or {}\n"
            "                area, minutes = job.get(\"cleaned_area\"), job.get(\"cleaning_time\")\n"
            "                if not is_false_start(area, minutes):\n"
            "                    self._create_persistent_notification(\n"
            "                        f\"### {self._localize_notification('cleanup_completed')}\\n\\n\"\n"
            "                        + finished_line(self.hass.config.language, area, minutes, dt_util.now()),\n"
            "                        NOTIFICATION_ID_CLEANUP_COMPLETED,\n"
            "                    )\n",
            "coordinator.py",
        )
        # Nettoyage vu d'abord en pause (lancé puis mis en pause depuis l'appli), ou dont le statut
        # arrive après la tâche (messages des comptes Dreame / Mova) : départ annoncé quand le robot
        # nettoie.
        t = replace_once(
            t,
            "            elif previous_value == 0 and not self._device.status.fast_mapping and not self._device.status.cruising:\n",
            "            elif (\n"
            "                (announced or previous_value == 0)\n"
            "                and not self._device.status.fast_mapping\n"
            "                and not self._device.status.cruising\n"
            "            ):\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "        self._device.listen(self._task_status_changed, DreameVacuumProperty.TASK_STATUS)\n",
            "        self._device.listen(self._task_status_changed, DreameVacuumProperty.TASK_STATUS)\n"
            "        self._device.listen(self._cleaning_again, DreameVacuumProperty.STATUS)\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "    def _error_changed(self, previous_value=None) -> None:\n",
            "    def _cleaning_again(self, previous_value=None) -> None:\n"
            "        status = self._device.status\n"
            "        if self._completion_announced and not status.cleanup_completed and status.running and not status.returning:\n"
            "            self._task_status_changed(previous_value)\n"
            "\n"
            "    def _error_changed(self, previous_value=None) -> None:\n",
            "coordinator.py",
        )
        # Publicité de la Dreame Vacuum Card (non reprise) : bloc retiré, lien compris.
        t = regex_sub(
            t,
            r"\n            # Version check to ensure each user only sees dvc notification once\n"
            r"            if \(\n                frontend is not None\n.*?notification_id=f\"\{DOMAIN\}_dvc\",\n                \)\n",
            "\n",
            "coordinator.py",
        )
        return t

    edit(WORK / "coordinator.py", fn)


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
    edit(WORK / "dreame" / "protocol.py", lambda t: plain_strings(captcha_timeout(broker_address(check_broker_name(t)))))


def patch_device() -> None:
    def fn(t: str) -> str:
        # Zones : rappel facultatif sur accusé de réception du robot. L'éditeur amont applique
        # les zones localement avant l'envoi asynchrone : relire la carte ne prouve rien ; seul
        # ce rappel (appelé par update_map_data_async uniquement sur une réponse « code 0 ») le
        # prouve. Sans rappel, comportement amont inchangé.
        t = replace_once(
            t,
            "    def set_restricted_zone(self, walls=None, zones=None, no_mops=None) -> dict[str, Any] | None:\n",
            "    def set_restricted_zone(self, walls=None, zones=None, no_mops=None, cb=None) -> dict[str, Any] | None:\n",
            "dreame/device.py",
        )
        t = replace_once(
            t,
            '        return self.update_map_data_async({"vw": payload})\n',
            '        return self.update_map_data_async({"vw": payload}, cb)\n',
            "dreame/device.py",
        )
        # Renommer une carte ou une pièce : même rappel facultatif d'accusé de réception
        # (envoi asynchrone, sans réponse à vérifier autrement).
        t = replace_once(
            t,
            '    def rename_map(self, map_id: int, map_name: str = "") -> dict[str, Any] | None:\n',
            '    def rename_map(self, map_id: int, map_name: str = "", cb=None) -> dict[str, Any] | None:\n',
            "dreame/device.py",
        )
        t = replace_once(
            t,
            '        return self.update_map_data_async({"nrism": {map_id: {"name": map_name if len(map_name) else None}}})\n',
            '        return self.update_map_data_async({"nrism": {map_id: {"name": map_name if len(map_name) else None}}}, cb)\n',
            "dreame/device.py",
        )
        t = replace_once(
            t,
            "    def set_segment_name(self, segment_id: int, segment_type: int, custom_name: str = None) -> dict[str, Any] | None:\n",
            "    def set_segment_name(\n"
            "        self, segment_id: int, segment_type: int, custom_name: str = None, cb=None\n"
            "    ) -> dict[str, Any] | None:\n",
            "dreame/device.py",
        )
        t = replace_once(
            t,
            "                if self.status.current_map:\n"
            '                    data["mapid"] = self.status.current_map.map_id\n'
            "                return self.update_map_data_async(data)\n",
            "                if self.status.current_map:\n"
            '                    data["mapid"] = self.status.current_map.map_id\n'
            "                return self.update_map_data_async(data, cb)\n",
            "dreame/device.py",
        )
        # Suppression d'une programmation du robot : la spécification MIoT donne le paramètre
        # « timer-id » (8.3) au format chaîne ; envoyé en nombre, le robot répond « code 0 » mais
        # ne supprime rien (D10 Plus : la programmation revient à la relecture suivante).
        t = replace_once(
            t,
            '                    "piid": PIID(DreameVacuumProperty.SCHEDULE_ID, self.property_mapping),\n'
            '                    "value": schedule_id,\n',
            '                    "piid": PIID(DreameVacuumProperty.SCHEDULE_ID, self.property_mapping),\n'
            '                    "value": str(schedule_id),\n',
            "dreame/device.py",
        )
        # Comptes Dreame / Mova, robot au repos : la v2.0.5 relit son état dans le cloud toutes les
        # 10 s, même endormi à sa base (régression reconnue par l'amont, Tasshack/dreame-vacuum#2029).
        # Une lecture par minute suffit à rattraper un message perdu. En activité (et une minute
        # après), pendant une sauvegarde de carte ou après la remise à zéro d'un consommable :
        # inchangé. Un robot à l'arrêt en attente (STANDBY) est au repos, pas en activité :
        # l'amont l'interrogeait toutes les 3 s.
        t = replace_once(
            t,
            "        active = bool(\n            self.status.active\n            or self.status.started\n",
            "        active = bool(\n            self.status.running\n            or self.status.started\n",
            "dreame/device.py",
        )
        t = replace_once(
            t,
            "        self._last_active: float = 0  # Last active state change time\n",
            "        self._last_active: float = 0  # Last active state change time\n"
            "        self._last_resting_poll: float | None = None  # Last forced read of a resting robot\n",
            "dreame/device.py",
        )
        t = replace_once(
            t,
            "            if forced_properties:\n"
            "                force_request_properties = True\n",
            "            if not (\n"
            "                recently_active\n"
            "                or self._consumable_change\n"
            "                or self.status.map_backup_status == DreameVacuumMapBackupStatus.RUNNING.value\n"
            "                or self.status.map_recovery_status == DreameVacuumMapRecoveryStatus.RUNNING.value\n"
            "            ):\n"
            "                tick = time.monotonic()\n"
            "                if self._last_resting_poll is not None and tick - self._last_resting_poll < 60:\n"
            "                    forced_properties = []\n"
            "                elif forced_properties:\n"
            "                    self._last_resting_poll = tick\n"
            "\n"
            "            if forced_properties:\n"
            "                force_request_properties = True\n",
            "dreame/device.py",
        )
        # Progression détaillée (4.66) : la v2.0.5 la demande à part, après toutes les autres
        # propriétés. Sans réponse à cette seule lecture, la connexion entière échouait
        # (« cloud injoignable »). Les autres ont répondu : le robot est joignable, on s'en passe.
        t = replace_once(
            t,
            "            result = self._protocol.get_properties(\n"
            "                [\n"
            "                    {\n"
            '                        "did": str(DreameVacuumProperty.CLEANING_PROGRESS_INFO.value),\n'
            "                        **self.property_mapping[DreameVacuumProperty.CLEANING_PROGRESS_INFO],\n"
            "                    }\n"
            "                ],\n"
            "                timeout=10,\n"
            "            )\n",
            "            try:\n"
            "                result = self._protocol.get_properties(\n"
            "                    [\n"
            "                        {\n"
            '                            "did": str(DreameVacuumProperty.CLEANING_PROGRESS_INFO.value),\n'
            "                            **self.property_mapping[DreameVacuumProperty.CLEANING_PROGRESS_INFO],\n"
            "                        }\n"
            "                    ],\n"
            "                    timeout=10,\n"
            "                )\n"
            "            except Exception as ex:\n"
            "                if not results:\n"
            "                    raise\n"
            '                _LOGGER.debug("Cleaning progress not available: %s", ex)\n'
            "                self._protocol._connected = True  # The other properties were answered\n"
            "                result = None\n",
            "dreame/device.py",
        )
        # Restauration sans réponse du robot : l'amont lit response[0] même quand response
        # vaut None (TypeError incompréhensible) ; il lève maintenant son vrai refus.
        return replace_once(
            t,
            '            raise InvalidActionException(key="map_recovery_failed", error=response[0]["code"])\n',
            '            raise InvalidActionException(\n'
            '                key="map_recovery_failed", error=response[0]["code"] if response else "no response"\n'
            "            )\n",
            "dreame/device.py",
        )

    edit(WORK / "dreame" / "device.py", lambda t: end_task_once(fn(t)))


def end_task_once(t: str) -> str:
    """Tâche arrêtée ou robot renvoyé à la base depuis HA : une seule fin.

    Le pilote note tout de suite la tâche comme terminée. Deux relevés la relançaient ensuite
    (faux départ : surface et durée remises à zéro, puis « Nettoyage terminé » une 2e fois) :
    - pendant son retour, le robot répète son ancienne tâche jusqu'à son arrivée (D10 Plus,
      2026-12-22 : terminé 19:44:17, « nettoyage » 19:44:24, terminé 19:44:50). Un retour mis
      en pause n'est pas une répétition : ignoré, « Démarrer » lancerait un nettoyage complet ;
    - un relevé demandé avant que le robot ait reçu l'ordre décrit l'état d'avant. L'amont
      écarte déjà ceux qu'un message du robot a dépassés (_push_time) : même règle pour un
      ordre, de l'état noté ici jusqu'à la réponse du robot (la fin de tâche lit d'abord les
      consommables sur le réseau : une seconde environ, pendant laquelle le minuteur relève)."""
    t = replace_once(
        t,
        '                value = prop["value"]\n'
        "                dirty = self._dirty_data.get(did)\n",
        '                value = prop["value"]\n'
        "                if did == DreameVacuumProperty.TASK_STATUS.value and self._repeats_ended_task(value, properties):\n"
        "                    continue\n"
        "                dirty = self._dirty_data.get(did)\n",
        "dreame/device.py",
    )
    t = replace_once(
        t,
        "    def _update_status(self, task_status: DreameVacuumTaskStatus, status: DreameVacuumStatus) -> None:\n"
        '        """Update status properties on memory for map renderer to update the image before action is sent to the device."""\n',
        "    def _repeats_ended_task(self, value: Any, properties: list) -> bool:\n"
        '        """Tâche déjà terminée ici, encore annoncée par le robot qui rentre à sa base."""\n'
        "        if self.data.get(DreameVacuumProperty.TASK_STATUS.value) != DreameVacuumTaskStatus.COMPLETED.value:\n"
        "            return False\n"
        "        if value not in ENDED_TASK_REPEATS:\n"
        "            return False\n"
        "        status = self.data.get(DreameVacuumProperty.STATUS.value)\n"
        "        for prop in properties:\n"
        '            if isinstance(prop, dict) and str(prop.get("did")) == str(DreameVacuumProperty.STATUS.value):\n'
        '                status = prop.get("value", status)\n'
        "        return status == DreameVacuumStatus.BACK_HOME.value\n"
        "\n"
        "    def _ignore_older_readings(self, sending: bool = False) -> None:\n"
        '        """Un relevé demandé avant que le robot ait reçu l\'ordre décrit l\'état d\'avant.\n'
        "\n"
        "        `sending` : l'ordre part, aucun relevé ne compte jusqu'à sa réponse (call_action),\n"
        '        30 s au plus si elle ne vient jamais."""\n'
        "        until = time.monotonic() + (30 if sending else 0)\n"
        "        for prop in (DreameVacuumProperty.STATE, DreameVacuumProperty.STATUS, DreameVacuumProperty.TASK_STATUS):\n"
        "            self._push_time[prop.value] = until\n"
        "\n"
        "    def _update_status(\n"
        "        self, task_status: DreameVacuumTaskStatus, status: DreameVacuumStatus, sending: bool = True\n"
        "    ) -> None:\n"
        '        """Update status properties on memory for map renderer to update the image before action is sent to the device."""\n'
        "        self._ignore_older_readings(sending)\n",
        "dreame/device.py",
    )
    # Fin d'« aller à » : l'ordre d'arrêt est déjà parti quand l'état est noté.
    t = replace_once(
        t,
        "                        self._update_status(DreameVacuumTaskStatus.COMPLETED, DreameVacuumStatus.STANDBY)\n"
        "                except:\n",
        "                        self._update_status(DreameVacuumTaskStatus.COMPLETED, DreameVacuumStatus.STANDBY, False)\n"
        "                except:\n",
        "dreame/device.py",
    )
    # Pause : même course (un relevé d'avant montrait un instant le robot reparti).
    t = replace_once(
        t,
        "        returning = self.status.returning\n"
        "        if not self.status.paused:\n",
        "        returning = self.status.returning\n"
        "        self._ignore_older_readings(True)\n"
        "        if not self.status.paused:\n",
        "dreame/device.py",
    )
    # Retour à la base : minuteur repoussé d'abord, comme pour les autres ordres.
    t = replace_once(
        t,
        "        if self.status.started or (not self.status.started and self.status.returning_paused):\n"
        "            self._update_property(DreameVacuumProperty.TASK_STATUS, DreameVacuumTaskStatus.COMPLETED.value)\n",
        "        self.schedule_update(10, True)\n"
        "        self._ignore_older_readings(True)\n"
        "        if self.status.started or (not self.status.started and self.status.returning_paused):\n"
        "            self._update_property(DreameVacuumProperty.TASK_STATUS, DreameVacuumTaskStatus.COMPLETED.value)\n",
        "dreame/device.py",
    )
    # Réponse du robot (ou échec) : les relevés suivants comptent de nouveau.
    t = replace_once(
        t,
        "            if self._map_manager and (action is DreameVacuumAction.START or action is DreameVacuumAction.START_CUSTOM):\n"
        "                self._map_manager.request_next_map(True, 1)\n"
        "            return\n"
        "\n"
        "        # Schedule update for retrieving new properties after action sent\n",
        "            if self._map_manager and (action is DreameVacuumAction.START or action is DreameVacuumAction.START_CUSTOM):\n"
        "                self._map_manager.request_next_map(True, 1)\n"
        "            return\n"
        "        finally:\n"
        "            if cleaning_action:\n"
        "                self._ignore_older_readings()\n"
        "\n"
        "        # Schedule update for retrieving new properties after action sent\n",
        "dreame/device.py",
    )
    return replace_once(
        t,
        "\n\nclass DreameVacuumDevice:\n",
        "\n"
        "# Tâches qu'un robot renvoyé à sa base peut encore annoncer pendant son retour.\n"
        "ENDED_TASK_REPEATS = frozenset(\n"
        "    status.value\n"
        "    for status in (\n"
        "        DreameVacuumTaskStatus.AUTO_CLEANING,\n"
        "        DreameVacuumTaskStatus.ZONE_CLEANING,\n"
        "        DreameVacuumTaskStatus.SEGMENT_CLEANING,\n"
        "        DreameVacuumTaskStatus.SPOT_CLEANING,\n"
        "        DreameVacuumTaskStatus.AUTO_CLEANING_PAUSED,\n"
        "        DreameVacuumTaskStatus.ZONE_CLEANING_PAUSED,\n"
        "        DreameVacuumTaskStatus.SEGMENT_CLEANING_PAUSED,\n"
        "        DreameVacuumTaskStatus.SPOT_CLEANING_PAUSED,\n"
        "        DreameVacuumTaskStatus.MOPPING_PAUSED,\n"
        "        DreameVacuumTaskStatus.AUTO_MOPPING_PAUSED,\n"
        "        DreameVacuumTaskStatus.ZONE_MOPPING_PAUSED,\n"
        "        DreameVacuumTaskStatus.SEGMENT_MOPPING_PAUSED,\n"
        "    )\n"
        ")\n"
        "\n\nclass DreameVacuumDevice:\n",
        "dreame/device.py",
    )


def mask_secrets(t: str) -> str:
    """Mot de passe et jeton : champs masqués, jamais pré-remplis (le mot de passe enregistré
    n'est pas renvoyé au navigateur à la réauthentification)."""
    t = replace_once(
        t,
        "from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig\n",
        "from homeassistant.helpers.selector import (\n"
        "    SelectSelector,\n"
        "    SelectSelectorConfig,\n"
        "    TextSelector,\n"
        "    TextSelectorConfig,\n"
        "    TextSelectorType,\n"
        ")\n",
        "flow_base.py",
    )
    secret = "TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))"
    t = replace_once(
        t, "vol.Required(CONF_TOKEN, default=self.token): str,", f"vol.Required(CONF_TOKEN): {secret},", "flow_base.py"
    )
    # Trois formulaires de compte (réauthentification, Xiaomi, Dreame / Mova / Trouver).
    return regex_sub(
        t,
        re.escape("vol.Required(CONF_PASSWORD, default=self.password): str,"),
        f"vol.Required(CONF_PASSWORD): {secret},",
        "flow_base.py",
        3,
    )


def write_flow_base(upstream_src: Path) -> None:
    # Le flux amont devient une base ; notre config_flow.py l'étend (import Tasshack).
    shutil.copy2(upstream_src / "config_flow.py", WORK / "flow_base.py")
    edit(WORK / "flow_base.py", mask_secrets)

    def fn(t: str) -> str:
        # Formulaire de clé de la Dreame Vacuum Card (non reprise) : jamais affiché sans elle.
        # L'étape reste (elle crée l'entrée), sans son formulaire ni ses liens.
        return regex_sub(
            t,
            r"\n        from \.const import DVC\n\n        return self\.async_show_form\(\n"
            r"            step_id=\"dvc\",\n.*?errors=\{\},\n        \)\n",
            "\n        # Carte payante non reprise : pas de formulaire de clé.\n"
            "        return await self.async_step_dvc({})\n",
            "flow_base.py",
        )

    edit(WORK / "flow_base.py", fn)


def strip_dvc_strings(node, path=""):
    """Retire les chaînes propres à la Dreame Vacuum Card."""
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        sub = f"{path}.{key}"
        if key in ("dvc", "dvc_key") or sub.startswith(".entity_component.frontend_"):
            if key != "frontend_title":
                continue
        out[key] = strip_dvc_strings(value, sub)
    return out


def deep_merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def patch_translations() -> None:
    for path in (WORK / "translations").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        data = strip_dvc_strings(data)
        text = json.dumps(data, ensure_ascii=False, indent=2).replace("Dreame Vacuum", "Dreame Control")
        data = json.loads(text)
        overlay = OVERLAY / "translations" / path.name
        if not overlay.exists():
            overlay = OVERLAY / "translations" / "en.json"
        deep_merge(data, json.loads(overlay.read_text(encoding="utf-8")))
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_manifest(upstream: dict, tag: str) -> None:
    path = WORK / "manifest.json"
    current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    manifest = {
        "domain": DOMAIN,
        "name": "Dreame Control",
        "after_dependencies": sorted(set(upstream.get("after_dependencies", [])) | OWN_AFTER_DEPENDENCIES),
        "codeowners": ["@Flybrow"],
        "config_flow": True,
        # image_upload : images de fond de la carte (control/local_map.py).
        "dependencies": sorted(set(upstream.get("dependencies", [])) | {"frontend", "http", "image_upload", "panel_custom", "websocket_api"}),
        "documentation": "https://github.com/Flybrow/dreame-control-for-home-assistant",
        "iot_class": upstream.get("iot_class", "cloud_polling"),
        "issue_tracker": "https://github.com/Flybrow/dreame-control-for-home-assistant/issues",
        "requirements": upstream.get("requirements", []),
        "version": current.get("version", "0.1.0"),
    }
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[sync] manifest : backend amont {tag}, version {manifest['version']}")


def remove(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)


def swap() -> None:
    """Remplace l'intégration par la copie de travail (ancienne version rétablie en cas d'échec)."""
    remove(OLD)
    DEST.rename(OLD)
    try:
        WORK.rename(DEST)
    except OSError:
        OLD.rename(DEST)
        raise
    remove(OLD)


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else VERSION_FILE.read_text(encoding="utf-8").strip()
    DEST.mkdir(parents=True, exist_ok=True)
    remove(WORK)
    shutil.copytree(DEST, WORK, ignore=shutil.ignore_patterns("__pycache__"))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = clone(tag, Path(tmp) / "upstream")
            sha = check_commit(tag, Path(tmp) / "upstream")
            upstream_manifest = copy_upstream(src)
            write_flow_base(src)
            license_text = lf((Path(tmp) / "upstream" / "LICENSE").read_bytes())
        patch_const()
        patch_camera()
        patch_init()
        patch_services()
        patch_button()
        patch_sensor()
        patch_vacuum()
        patch_coordinator()
        patch_entity()
        patch_protocol()
        patch_device()
        patch_translations()
        write_manifest(upstream_manifest, tag)
        # Avis de licence dans le paquet installé (HACS n'installe que ce dossier).
        # Fins de ligne LF : résultat identique quel que soit le système qui synchronise.
        for name in ("LICENSE", "THIRD_PARTY_NOTICES"):
            (WORK / name).write_bytes(lf((ROOT / name).read_bytes()))
        (WORK / "LICENSE.upstream").write_bytes(license_text)
        swap()
    finally:
        remove(WORK)
    (ROOT / "upstream" / "LICENSE").write_bytes(license_text)
    VERSION_FILE.write_text(tag + "\n", encoding="utf-8", newline="\n")
    COMMIT_FILE.write_text(sha + "\n", encoding="utf-8", newline="\n")
    print(f"[sync] OK : backend {tag} ({sha[:12]}) synchronisé")


if __name__ == "__main__":
    main()
