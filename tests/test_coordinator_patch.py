"""Transformations du code amont (scripts/sync_upstream.py) vérifiées sur le code généré."""

import threading
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components import persistent_notification
from homeassistant.helpers import entity_registry as er

from custom_components.dreame_control.const import DOMAIN
from custom_components.dreame_control.coordinator import DreameVacuumDataUpdateCoordinator

from .ha_tools import MockConfigEntry, async_capture_events


def _coordinator(not_performed: bool):
    return SimpleNamespace(
        _device=SimpleNamespace(status=SimpleNamespace(auto_emptying_not_performed=not_performed)),
        _create_persistent_notification=MagicMock(),
        _remove_persistent_notification=MagicMock(),
        _fire_event=MagicMock(),
        _localize_notification=lambda key: key,
    )


def _real_coordinator(hass, **data):
    """Vrai coordinateur, pilote simulé."""
    entry = MockConfigEntry(domain=DOMAIN, title="Robot", data={"name": "Robot", "host": "", "token": "", **data})
    entry.add_to_hass(hass)
    with (
        patch("custom_components.dreame_control.coordinator.DreameVacuumDevice") as device,
        patch("homeassistant.helpers.frame.report_usage"),  # créé ici hors d'une intégration
    ):
        return DreameVacuumDataUpdateCoordinator(hass, entry=entry), device.return_value


@pytest.mark.parametrize("account_only", [False, True], ids=["réseau local", "compte seulement"])
async def test_refused_account_keeps_a_robot_on_the_local_network_usable(hass, account_only):
    # Mot de passe changé, vérification redemandée : l'intégration était rechargée et le robot restait
    # indisponible jusqu'à la reconnexion, alors que seuls la carte et l'historique ont besoin du compte.
    account = {"username": "u", "password": "p", "country": "de", "account_type": "mi"}
    coordinator, device = _real_coordinator(hass, **account)
    coordinator._ready, coordinator._has_temporary_map = True, device.status.has_temporary_map
    device.auth_failed, device.available = True, True
    device._protocol.prefer_cloud = account_only
    updates = []
    coordinator.async_add_listener(lambda: updates.append(1))
    with (
        patch.object(hass.config_entries, "async_schedule_reload") as reload,
        patch("homeassistant.config_entries.async_process_deps_reqs"),  # interface absente ici
    ):
        for _ in range(3):
            coordinator.async_set_updated_data()
            await hass.async_block_till_done()
    asked = [flow["context"]["source"] for flow in hass.config_entries.flow.async_progress()]
    if account_only:  # le rechargement demande lui-même la reconnexion
        assert (reload.called, len(updates), asked) == (True, 0, [])
    else:  # l'état du robot suit toujours, la reconnexion est demandée une fois
        assert (reload.called, len(updates), asked) == (False, 3, ["reauth"])
    await coordinator.async_shutdown()


async def test_end_of_task_follows_the_task_and_the_status(hass):
    # Vrai coordinateur : les annonces de fin et de départ écoutent la tâche et le statut du robot.
    from custom_components.dreame_control.dreame.types import DreameVacuumProperty

    coordinator, device = _real_coordinator(hass)
    listeners = [call.args for call in device.listen.call_args_list]
    assert (coordinator._task_status_changed, DreameVacuumProperty.TASK_STATUS) in listeners
    assert (coordinator._cleaning_again, DreameVacuumProperty.STATUS) in listeners


def test_dust_notification_not_recreated_at_startup():
    # Démarrage (valeur précédente inconnue) avec un vidage sauté la veille : rien.
    fake = _coordinator(True)
    DreameVacuumDataUpdateCoordinator._dust_collection_changed(fake, None)
    fake._create_persistent_notification.assert_not_called()
    # Passage réel pendant que HA tourne : notification.
    DreameVacuumDataUpdateCoordinator._dust_collection_changed(fake, 1)
    fake._create_persistent_notification.assert_called_once()
    # Vidage effectué : la notification disparaît, au démarrage comme ensuite.
    fake = _coordinator(False)
    DreameVacuumDataUpdateCoordinator._dust_collection_changed(fake, None)
    fake._remove_persistent_notification.assert_called_once()


def test_restore_without_robot_answer_raises_a_real_refusal():
    # Sans réponse du robot, l'amont lisait response[0] sur None (TypeError illisible) :
    # la restauration lève maintenant son vrai refus, et l'état de restauration est rétabli.
    from custom_components.dreame_control.dreame.device import DreameVacuumDevice
    from custom_components.dreame_control.dreame.exceptions import InvalidActionException
    from custom_components.dreame_control.dreame.types import DreameVacuumProperty

    for answer in (None, []):
        update_property = MagicMock()
        fake = SimpleNamespace(
            status=SimpleNamespace(
                map_recovery_status=0,
                selected_map=SimpleNamespace(map_id=3),
                map_data_list={3: object()},
                started=False,
                current_map=None,
            ),
            schedule_update=MagicMock(),
            _map_manager=SimpleNamespace(schedule_update=MagicMock(), selected_map=SimpleNamespace(map_id=3)),
            capability=SimpleNamespace(lidar_navigation=True),
            _update_property=update_property,
            property_mapping={DreameVacuumProperty.MAP_RECOVERY: {"siid": 6, "piid": 99}},
            _protocol=SimpleNamespace(set_property=MagicMock(return_value=answer)),
        )
        with pytest.raises(InvalidActionException) as err:
            DreameVacuumDevice.restore_map_from_file(fake, "https://example.invalid/map", 3)
        assert err.value.translation_key == "map_recovery_failed"
        assert err.value.translation_placeholders == {"error": "no answer"}
        # Statut « en cours » posé puis remis à sa valeur d'avant.
        assert update_property.call_args_list[-1].args == (DreameVacuumProperty.MAP_RECOVERY_STATUS, 0, False)


def test_cleanup_completed_notification_gives_end_time_and_area():
    # Fin de nettoyage dans la cloche de HA : l'heure de fin, la surface et la durée suivent
    # le titre (sans elles, plusieurs « Nettoyage terminé » identiques ne se distinguaient pas).
    from datetime import datetime

    job = {"cleaned_area": 21, "cleaning_time": 34, "completed": True}
    fake = SimpleNamespace(
        _device=SimpleNamespace(status=SimpleNamespace(cleanup_completed=True, job=job, fast_mapping=False, cruising=False)),
        _completion_announced=False,
        hass=SimpleNamespace(config=SimpleNamespace(language="fr")),
        _create_persistent_notification=MagicMock(),
        _fire_event=MagicMock(),
        _localize_notification=lambda key: "Nettoyage terminé",
    )
    with patch("homeassistant.util.dt.now", return_value=datetime(2026, 12, 13, 15, 43, 7)):
        DreameVacuumDataUpdateCoordinator._task_status_changed(fake, 2)
    content, notification_id = fake._create_persistent_notification.call_args.args
    assert content == "### Nettoyage terminé\n\nTerminé à 15:43 : 21 m² en 34 min."
    assert notification_id == "cleanup_completed"
    fake._fire_event.assert_called_once_with("task_status", job)

    # Anglais, et valeurs inconnues : point d'interrogation plutôt qu'une erreur.
    fake.hass.config.language = "en"
    fake._device.status.job = {"completed": True}
    fake._completion_announced = False
    fake._create_persistent_notification.reset_mock()
    with patch("homeassistant.util.dt.now", return_value=datetime(2026, 12, 13, 9, 5)):
        DreameVacuumDataUpdateCoordinator._task_status_changed(fake, 2)
    assert fake._create_persistent_notification.call_args.args[0].endswith("\n\nFinished at 09:05: ? m² in ? min.")

    # Fausse fin du départ (0 m², 0 min) : pas de notification, l'événement reste émis.
    fake._device.status.job = {"cleaned_area": 0, "cleaning_time": 0, "completed": True}
    fake._completion_announced = False
    fake._create_persistent_notification.reset_mock()
    fake._fire_event.reset_mock()
    DreameVacuumDataUpdateCoordinator._task_status_changed(fake, 2)
    fake._create_persistent_notification.assert_not_called()
    fake._fire_event.assert_called_once_with("task_status", fake._device.status.job)

    # Premier relevé au démarrage (valeur précédente inconnue) : pas de notification.
    fake._device.status.job = job
    fake._completion_announced = False
    fake._create_persistent_notification.reset_mock()
    DreameVacuumDataUpdateCoordinator._task_status_changed(fake, None)
    fake._create_persistent_notification.assert_not_called()


async def test_upstream_cleanup_keeps_named_zone_buttons(hass):
    # Au démarrage, l'amont retire du registre les boutons qu'il ne connaît pas : les boutons
    # des zones nommées (à nous) étaient supprimés puis recréés à chaque démarrage.
    from homeassistant.helpers import entity_registry as er

    from custom_components.dreame_control.button import BUTTONS
    from custom_components.dreame_control.entity import remove_entities

    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    reg = er.async_get(hass)
    zone = reg.async_get_or_create(
        "button", DOMAIN, "aa:bb_cleaning_zone_abc123", config_entry=entry,
        suggested_object_id="robot_clean_sofa", translation_key="cleaning_zone",
    )
    gone = reg.async_get_or_create(
        "button", DOMAIN, "aa:bb_old_button", config_entry=entry,
        suggested_object_id="robot_old_button", translation_key="old_button",
    )
    remove_entities(hass, entry, SimpleNamespace(device=SimpleNamespace()), "button", BUTTONS)
    assert reg.async_get(zone.entity_id) is not None
    # Un vrai bouton disparu de l'amont est toujours retiré.
    assert reg.async_get(gone.entity_id) is None


def test_protocol_strings_in_plain_text_and_captcha_timeout():
    # Chaînes du protocole cloud en clair (plus de bloc base64 compressé) ; image du captcha
    # avec un délai.
    from pathlib import Path

    from custom_components.dreame_control.dreame import protocol

    assert isinstance(protocol.DREAME_STRINGS, tuple) and all(isinstance(s, str) for s in protocol.DREAME_STRINGS)
    assert len(protocol.DREAME_STRINGS) == 92
    assert protocol.DREAME_STRINGS[0] == ".iot.dreame.tech"
    assert protocol.DREAME_STRINGS[50] == ".iot.mova-tech.com"
    assert protocol.DREAME_STRINGS[52] == ".iot.trouver-tech.com"
    # Serveur MQTT de l'appli (v2.0.4). Au-delà, l'amont a le compte et le secret du service qui lui
    # donnait son adresse (v2.0.5) : le DNS du système suffit, ils ne sont pas repris.
    assert protocol.DREAME_STRINGS[-1] == "app.mt."
    source = Path(protocol.__file__).read_text(encoding="utf-8")
    assert "b64decode(DREAME_STRINGS)" not in source
    assert "session.get(url, timeout=10)" in source

def test_mqtt_broker_certificate_must_name_the_server():
    # Serveur MQTT (autorité privée de Dreame) : une chaîne valide ne suffit plus, le certificat
    # doit porter le nom du serveur (ou être l'un de ceux, épinglés, des serveurs de Dreame).
    import datetime
    import hashlib

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from cryptography.x509.oid import NameOID

    from custom_components.dreame_control.dreame import protocol

    def leaf(*names):
        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "iot.dreame.tech")])
        builder = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(1)
            .not_valid_before(datetime.datetime(2000, 1, 1))
            .not_valid_after(datetime.datetime(2900, 1, 1))
        )
        if names:
            builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), False)
        return builder.sign(key, hashes.SHA256())

    def body(cert):
        der = cert.public_bytes(Encoding.DER)
        entry = len(der).to_bytes(3, "big") + der
        return len(entry).to_bytes(3, "big") + entry

    socket_class = protocol.DreameVacuumDreameHomeCloudProtocol.DreameTLSSocket

    def verify(cert, host):
        sock = socket_class.__new__(socket_class)
        sock._sni, sock._private_ca = host, True
        # Chaîne valide pour l'autorité privée de Dreame (simulée).
        with patch.object(protocol, "X509StoreContext") as context:
            context.return_value.verify_certificate.return_value = None
            return sock._verify_chain(body(cert), False)

    broker = leaf("iot.dreame.tech", "*.mt.eu.iot.dreame.tech", "*.mt.us.iot.dreame.tech")
    assert verify(broker, "10000.mt.eu.iot.dreame.tech") is not None
    # Serveur de l'appli, utilisé depuis la v2.0.4 de l'amont.
    assert verify(broker, "app.mt.eu.iot.dreame.tech") is not None
    # Autre nom : refusé (le chemin public refuse ensuite cette chaîne privée).
    with pytest.raises(ConnectionError, match="certificate verify failed"):
        verify(broker, "10000.mt.cn.iot.example.com")
    with pytest.raises(ConnectionError, match="certificate verify failed"):
        verify(leaf(), "10000.mt.eu.iot.dreame.tech")
    # Un seul niveau sous le joker.
    with pytest.raises(ConnectionError, match="certificate verify failed"):
        verify(broker, "a.10000.mt.eu.iot.dreame.tech")
    # Clé épinglée d'un serveur de Dreame : acceptée même sous un autre nom.
    pinned = leaf()
    spki = pinned.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
    with patch.object(socket_class, "_broker_keys", frozenset({hashlib.sha256(spki).hexdigest()})):
        assert verify(pinned, "10000.mt.eu.iot.trouver-tech.com") is not None


def test_one_cleaning_end_is_announced_once():
    # Le robot renvoie « statut : en charge » et « tâche : terminée » dans le même relevé : le code
    # amont signale alors la fin deux fois (changement de statut, puis changement de tâche). À
    # cheval sur deux secondes, la cloche de HA gardait deux « Nettoyage terminé » identiques.
    from custom_components.dreame_control.dreame.device import DreameVacuumDevice
    from custom_components.dreame_control.dreame.types import (
        DreameVacuumProperty as P,
        DreameVacuumStatus as S,
        DreameVacuumTaskStatus as T,
    )

    device = DreameVacuumDevice("Robot", "127.0.0.1", "0" * 32)
    device.info = SimpleNamespace(model="dreame.vacuum.r2205", version=1316)
    device._protocol = MagicMock(cloud=None, dreame_cloud=False, prefer_cloud=False)  # aucun accès réseau
    device.schedule_update = MagicMock()
    fake = SimpleNamespace(
        _device=device,
        _completion_announced=False,
        hass=SimpleNamespace(config=SimpleNamespace(language="fr")),
        _create_persistent_notification=MagicMock(),
        _fire_event=MagicMock(),
        _localize_notification=lambda key: key,
    )
    device.listen(lambda previous: DreameVacuumDataUpdateCoordinator._task_status_changed(fake, previous), P.TASK_STATUS)

    def read(**values):
        device._handle_properties([{"did": P[name].value, "code": 0, "value": value} for name, value in values.items()])

    def ends():
        return [c for c in fake._fire_event.call_args_list if c.args[1]["completed"]]

    read(STATUS=S.CHARGING.value, TASK_STATUS=T.COMPLETED.value, CLEANED_AREA=22, CLEANING_TIME=34)
    for area in (19, 21):  # deux nettoyages de suite : chacun a sa notification
        fake._fire_event.reset_mock()
        fake._create_persistent_notification.reset_mock()
        read(STATUS=S.SEGMENT_CLEANING.value, TASK_STATUS=T.SEGMENT_CLEANING.value)
        read(CLEANED_AREA=area, CLEANING_TIME=25)
        read(STATUS=S.BACK_HOME.value)
        assert ends() == []
        read(STATUS=S.CHARGING.value, TASK_STATUS=T.COMPLETED.value)
        assert fake._create_persistent_notification.call_count == 1
        assert f"{area} m² en 25 min" in fake._create_persistent_notification.call_args.args[0]
        assert len(ends()) == 1


@pytest.mark.parametrize(
    ("shown", "warning", "state"),
    [
        ("_has_warning", "warning", "has_warning"),
        ("_low_water", "low_water", "low_water"),
        ("_drainage_status", "drainage_status", "draining_complete"),
    ],
)
async def test_warning_dismissed_in_home_assistant_is_forgotten_by_the_robot(hass, shown, warning, state):
    """Avertissement retiré de la cloche (seul, ou avec tous les autres messages) : le robot l'oublie aussi.
    Pas quand un autre message est retiré."""
    coordinator, device = _real_coordinator(hass)
    device.mac = "AA:BB"
    setattr(device.status, state, False)
    for remove in (persistent_notification.async_dismiss, lambda hass, _id: persistent_notification.async_dismiss_all(hass)):
        device.clear_warning.reset_mock()
        setattr(coordinator, shown, True)
        for notification_id in ("autre", f"{DOMAIN}_AA:BB_{warning}"):
            persistent_notification.async_create(hass, "Bac plein", notification_id=notification_id)
        persistent_notification.async_dismiss(hass, "autre")
        await hass.async_block_till_done()
        device.clear_warning.assert_not_called()
        remove(hass, f"{DOMAIN}_AA:BB_{warning}")
        await hass.async_block_till_done()
        device.clear_warning.assert_called_once()
        assert not getattr(coordinator, shown)
    await coordinator.async_shutdown()


async def test_events_of_the_robot_are_prepared_in_the_event_loop(hass):
    """Le pilote signale depuis son fil ; le registre des entités, lui, ne se lit que dans la boucle de HA."""
    coordinator, device = _real_coordinator(hass)
    device.mac, device.name, read = "AA:BB", "Robot", []
    events = async_capture_events(hass, f"{DOMAIN}_error")
    registry = er.async_get(hass)
    with patch("custom_components.dreame_control.coordinator.er.async_get", side_effect=lambda _: read.append(threading.get_ident()) or registry):
        await hass.async_add_executor_job(coordinator._fire_event, "error", {"code": 1})
        await hass.async_block_till_done()
    assert read == [threading.get_ident()]
    # Intégration déchargée juste après : l'événement part quand même, avec son robot.
    coordinator._fire_event("error", {"code": 2})
    await coordinator.async_shutdown()
    await hass.async_block_till_done()
    assert [event.data for event in events] == [{"entity_id": "vacuum.robot", "code": code} for code in (1, 2)]
