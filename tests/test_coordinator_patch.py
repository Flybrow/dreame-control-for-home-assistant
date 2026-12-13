"""Transformations du code amont (scripts/sync_upstream.py) vérifiées sur le code généré."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from custom_components.dreame_control.coordinator import DreameVacuumDataUpdateCoordinator


def _coordinator(not_performed: bool):
    return SimpleNamespace(
        _device=SimpleNamespace(status=SimpleNamespace(auto_emptying_not_performed=not_performed)),
        _create_persistent_notification=MagicMock(),
        _remove_persistent_notification=MagicMock(),
        _fire_event=MagicMock(),
        _localize_notification=lambda key: key,
    )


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


def test_no_paid_card_link_left():
    from pathlib import Path

    package = Path(__file__).resolve().parent.parent / "custom_components" / "dreame_control"
    for name in ("coordinator.py", "flow_base.py"):
        text = (package / name).read_text(encoding="utf-8")
        assert "tasshack.com" not in text, name


def test_restricted_zone_passes_acknowledgement_callback():
    # Zones : le rappel d'accusé de réception est transmis à l'envoi asynchrone amont
    # (sans lui, Dreame Control ne pourrait pas savoir si le robot a accepté les zones).
    from custom_components.dreame_control.dreame.device import DreameVacuumDevice

    sent = []
    fake = SimpleNamespace(
        _map_manager=None,
        status=SimpleNamespace(current_map=None),
        update_map_data_async=lambda payload, cb=None: sent.append((payload, cb)),
    )
    marker = object()
    DreameVacuumDevice.set_restricted_zone(fake, [], [[0, 0, 1, 1]], [], marker)
    assert sent and sent[0][1] is marker
    assert sent[0][0] == {"vw": {"line": [], "rect": [[0, 0, 1, 1]], "mop": []}}


def test_restore_without_robot_answer_raises_a_real_refusal():
    # Sans réponse du robot, l'amont lisait response[0] sur None (TypeError illisible) :
    # la restauration lève maintenant son vrai refus, et l'état de restauration est rétabli.
    import pytest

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
        assert err.value.translation_placeholders == {"error": "no response"}
        # Statut « en cours » posé puis remis à sa valeur d'avant.
        assert update_property.call_args_list[-1].args == (DreameVacuumProperty.MAP_RECOVERY_STATUS, 0, False)


def test_cleanup_completed_notification_gives_end_time_and_area():
    # Fin de nettoyage dans la cloche de HA : l'heure de fin, la surface et la durée suivent
    # le titre (sans elles, plusieurs « Nettoyage terminé » identiques ne se distinguaient pas).
    from datetime import datetime
    from unittest.mock import patch

    job = {"cleaned_area": 21, "cleaning_time": 34, "completed": True}
    fake = SimpleNamespace(
        _device=SimpleNamespace(status=SimpleNamespace(cleanup_completed=True, job=job, fast_mapping=False, cruising=False)),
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
    fake._create_persistent_notification.reset_mock()
    with patch("homeassistant.util.dt.now", return_value=datetime(2026, 12, 13, 9, 5)):
        DreameVacuumDataUpdateCoordinator._task_status_changed(fake, 2)
    assert fake._create_persistent_notification.call_args.args[0].endswith("\n\nFinished at 09:05: ? m² in ? min.")

    # Fausse fin du départ (0 m², 0 min) : pas de notification, l'événement reste émis.
    fake._device.status.job = {"cleaned_area": 0, "cleaning_time": 0, "completed": True}
    fake._create_persistent_notification.reset_mock()
    fake._fire_event.reset_mock()
    DreameVacuumDataUpdateCoordinator._task_status_changed(fake, 2)
    fake._create_persistent_notification.assert_not_called()
    fake._fire_event.assert_called_once_with("task_status", fake._device.status.job)

    # Premier relevé au démarrage (valeur précédente inconnue) : pas de notification.
    fake._create_persistent_notification.reset_mock()
    DreameVacuumDataUpdateCoordinator._task_status_changed(fake, None)
    fake._create_persistent_notification.assert_not_called()


async def test_upstream_cleanup_keeps_named_zone_buttons(hass):
    # Au démarrage, l'amont retire du registre les boutons qu'il ne connaît pas : les boutons
    # des zones nommées (à nous) étaient supprimés puis recréés à chaque démarrage.
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.dreame_control.button import BUTTONS
    from custom_components.dreame_control.const import DOMAIN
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
