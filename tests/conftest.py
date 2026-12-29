"""Configuration commune des tests."""

from unittest.mock import patch

import pytest

from custom_components.dreame_control.dreame.exceptions import DeviceException

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def driver_errors_in_english():
    """Traduction des erreurs du pilote (attribut de classe) : ne passe pas d'un test à l'autre."""
    with patch.object(DeviceException, "localize", None):
        yield
