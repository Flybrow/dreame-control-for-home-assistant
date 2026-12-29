"""Outils de test de Home Assistant : le paquet officiel, publié avec chaque version de HA depuis la 2026.11, ou
celui d'avant pour la plus ancienne version prise en charge."""

import pytest
from homeassistant.helpers import target

try:
    from pytest_homeassistant.common import (
        MockConfigEntry,
        MockEntityPlatform,
        async_capture_events,
        async_fire_time_changed,
        async_mock_service,
        mock_component,
    )
except ModuleNotFoundError:
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        MockEntityPlatform,
        async_capture_events,
        async_fire_time_changed,
        async_mock_service,
        mock_component,
    )

__all__ = [
    "MockConfigEntry",
    "MockEntityPlatform",
    "async_capture_events",
    "async_fire_time_changed",
    "async_mock_service",
    "mock_component",
    "with_exclude",
]

# « Sauf… » dans la cible d'une action : depuis Home Assistant 2026.11.
with_exclude = pytest.mark.skipif(
    not hasattr(target, "async_extract_excluded_entity_ids"), reason="cible sans « exclude » avant Home Assistant 2026.11"
)
