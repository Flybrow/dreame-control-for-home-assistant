"""Home Assistant 2026.10 au minimum (hacs.json) : les essais de l'amont pour des versions plus
anciennes ne servent plus à rien. Chacun est remplacé par ce que fait la version actuelle."""

from __future__ import annotations

from .tools import WORK, drop, edit, replace_once

ENTRY_ID = 'coordinator._entry.entry_id if hasattr(coordinator, "_entry") else coordinator.config_entry.entry_id'

# Pour chaque fichier : texte de l'amont, texte actuel.
CHANGES = {
    "vacuum.py": (
        (
            "from dataclasses import dataclass\nfrom homeassistant.helpers.importlib import async_import_module\n",
            "",
        ),
        (
            "from homeassistant.components.vacuum import (\n    StateVacuumEntity,\n",
            "from homeassistant.components.vacuum import (\n    Segment,\n    StateVacuumEntity,\n    VacuumActivity,\n",
        ),
        (
            "try:\n"
            "    from homeassistant.components.vacuum import Segment\n"
            "except ImportError:\n"
            "    from dataclasses import dataclass\n"
            "\n"
            "    @dataclass\n"
            "    class Segment:\n"
            "        id: str\n"
            "        name: str\n"
            "        group: str | None = None\n"
            "\n\n"
            'CLEAN_AREA_ENTITY_FEATURE = getattr(VacuumEntityFeature, "CLEAN_AREA", 0)\n'
            "\n",
            "",
        ),
        (
            "    activity_class = None\n"
            "    ## For backwards compatibility\n"
            "    try:\n"
            '        module = await async_import_module(hass, f"homeassistant.components.vacuum")\n'
            "        activity_class = module.VacuumActivity\n"
            "    except:\n"
            "        pass\n"
            "\n"
            "    async_add_entities([DreameVacuum(coordinator, activity_class)])\n",
            "    async_add_entities([DreameVacuum(coordinator)])\n",
        ),
        (
            "    def __init__(self, coordinator: DreameVacuumDataUpdateCoordinator, activity_class) -> None:\n",
            "    def __init__(self, coordinator: DreameVacuumDataUpdateCoordinator) -> None:\n",
        ),
        (
            "            self._attr_supported_features |= VacuumEntityFeature.MAP\n"
            "            if CLEAN_AREA_ENTITY_FEATURE:\n"
            "                self._attr_supported_features |= CLEAN_AREA_ENTITY_FEATURE\n"
            "        self._activity_class = activity_class\n",
            "            self._attr_supported_features |= VacuumEntityFeature.MAP | VacuumEntityFeature.CLEAN_AREA\n",
        ),
        (
            "        if CLEAN_AREA_ENTITY_FEATURE:\n            self._check_segments_changed()\n",
            "        self._check_segments_changed()\n",
        ),
        (
            "        if self._activity_class is None:\n            self._attr_state = self._vacuum_state\n",
            "",
        ),
        (
            "    def activity(self):\n"
            "        if self._activity_class is not None:\n"
            "            return self._activity_class(self._vacuum_state)\n"
            "        return self._vacuum_state\n",
            "    def activity(self) -> VacuumActivity:\n"
            '        """Return what the robot is doing, in the words of Home Assistant."""\n'
            "        return VacuumActivity(self._vacuum_state)\n",
        ),
    ),
    "entity.py": (
        (
            "from homeassistant.helpers.entity import DeviceInfo, Entity\n",
            "from homeassistant.helpers.entity import DeviceInfo\n",
        ),
        ('    _name_placeholder = hasattr(Entity, "_attr_translation_placeholders")\n', ""),
    ),
    "button.py": (
        (ENTRY_ID, "coordinator.config_entry.entry_id"),
        (
            "        if self._name_placeholder:\n"
            '            self._attr_translation_placeholders = {"name": value}\n'
            '            self.__dict__.pop("name", None)\n'
            "        else:\n"
            '            self._attr_name = self._localized_name("button", key, name.replace("_", " ").title(), name=value)\n',
            '        self._attr_translation_placeholders = {"name": value}\n'
            '        self.__dict__.pop("name", None)\n',
        ),
        # « name » ne servait qu'à l'ancienne façon.
        (
            "            if value.lower().startswith(key):\n"
            "                value = value[8:]\n"
            '            name = f"{key}_{value}"\n'
            "        else:\n"
            "            value = str(self.id)\n"
            '            name = f"{key}_{value}"\n',
            "            if value.lower().startswith(key):\n"
            "                value = value[8:]\n"
            "        else:\n"
            "            value = str(self.id)\n",
        ),
    ),
    "camera.py": (
        (ENTRY_ID, "coordinator.config_entry.entry_id"),
        (
            "            if not self._name_placeholder:\n"
            "                self._attr_name = self._localized_name(\n"
            '                    "camera", description.key, f"Current {description.key.replace(\'_\', \' \').title()}"\n'
            "                )\n",
            "",
        ),
        (
            "        if self._name_placeholder:\n"
            "            self._attr_translation_key = key\n"
            '            self._attr_translation_placeholders = {"name": name}\n'
            '            self.__dict__.pop("name", None)\n'
            "        else:\n"
            "            self._attr_name = self._localized_name(\n"
            "                \"camera\", key, f\"Saved {'Wifi ' if wifi_map else ''}Map {name}\", name=name\n"
            "            )\n",
            "        self._attr_translation_key = key\n"
            '        self._attr_translation_placeholders = {"name": name}\n'
            '        self.__dict__.pop("name", None)\n',
        ),
    ),
    "number.py": ((ENTRY_ID, "coordinator.config_entry.entry_id"),),
    "select.py": ((ENTRY_ID, "coordinator.config_entry.entry_id"),),
    "coordinator.py": (
        ("import inspect\n", ""),
        (
            '    _exception_placeholder = "translation_domain" in inspect.signature(HomeAssistantError.__init__).parameters\n\n',
            "",
        ),
        (
            "        if self._exception_placeholder:\n"
            "            raise error_type(\n"
            "                message, translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders\n"
            "            ) from exc\n"
            "        raise error_type(message) from exc\n",
            "        raise error_type(\n"
            "            message, translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders\n"
            "        ) from exc\n",
        ),
    ),
    "diagnostics.py": (
        (
            '    component = (hass.data.get("entity_components") or {}).get(Platform.VACUUM)\n',
            "    component = hass.data.get(DATA_COMPONENT)\n",
        ),
        (
            "from homeassistant.config_entries import ConfigEntry\n",
            "from homeassistant.components.vacuum import DATA_COMPONENT\nfrom homeassistant.config_entries import ConfigEntry\n",
        ),
        (
            "from homeassistant.helpers import entity_registry as er\n",
            "from homeassistant.helpers import entity_registry as er\n"
            "from homeassistant.helpers.device_registry import DeviceEntry\n",
        ),
        (
            "try:\n"
            "    from homeassistant.helpers.device_registry import DeviceEntry\n"
            "except ImportError:\n"
            "    DeviceEntry = Any\n"
            "\n",
            "",
        ),
        (
            '    entries_for_config_entry = getattr(er, "async_entries_for_config_entry", None)\n'
            "    if entries_for_config_entry is not None:\n"
            "        registry_entries = entries_for_config_entry(registry, entry.entry_id)\n"
            "    else:\n"
            "        registry_entries = [\n"
            "            registry_entry\n"
            "            for registry_entry in registry.entities.values()\n"
            "            if registry_entry.config_entry_id == entry.entry_id\n"
            "        ]\n",
            "    registry_entries = er.async_entries_for_config_entry(registry, entry.entry_id)\n",
        ),
    ),
    "dreame/protocol.py": (
        (
            '                            if paho.mqtt.__version__[0] > "1":\n'
            "                                self._client = self.DreameClient(\n"
            "                                        paho.mqtt.client.CallbackAPIVersion.VERSION1,\n"
            "                                        key,\n"
            "                                    clean_session=True,\n"
            "                                    userdata=self,\n"
            "                                )\n"
            "                            else:\n"
            "                                self._client = self.DreameClient(\n"
            "                                    key,\n"
            "                                    clean_session=True,\n"
            "                                    userdata=self,\n"
            "                                )\n",
            "                            self._client = self.DreameClient(\n"
            "                                paho.mqtt.client.CallbackAPIVersion.VERSION1,\n"
            "                                key,\n"
            "                                clean_session=True,\n"
            "                                userdata=self,\n"
            "                            )\n",
        ),
    ),
}


def room_name(platform: str) -> tuple[str, str]:
    """Nom des réglages d'une pièce : un texte traduit par HA, dont le numéro est remplacé."""
    return (
        "            if self._name_placeholder:\n"
        '                self._attr_translation_placeholders = {"index": str(self.segment_id)}\n'
        '                self.__dict__.pop("name", None)\n'
        "            else:\n"
        "                self._attr_name = self._localized_name(\n"
        f'                    "{platform}",\n'
        "                    self.entity_description.key,\n"
        '                    f"room_{self.segment_id}_{self.entity_description.key}".replace("_", " ").title(),\n'
        "                    index=self.segment_id,\n"
        "                )\n",
        '            self._attr_translation_placeholders = {"index": str(self.segment_id)}\n'
        '            self.__dict__.pop("name", None)\n',
    )


def patch_compat() -> None:
    for file, changes in CHANGES.items():

        def fn(t: str, file=file, changes=changes) -> str:
            for old, new in changes:
                t = replace_once(t, old, new, file)
            return t

        edit(WORK / file, fn)
    for platform in ("number", "select"):
        edit(
            WORK / f"{platform}.py",
            lambda t, platform=platform: replace_once(t, *room_name(platform), f"{platform}.py"),
        )

    def problem(t: str) -> str:
        t = drop(t, "binary_sensor.py", "PROBLEM_DEVICE_CLASS")
        return t.replace("device_class=PROBLEM_DEVICE_CLASS,", "device_class=BinarySensorDeviceClass.PROBLEM,")

    edit(WORK / "binary_sensor.py", problem)
    edit(WORK / "entity.py", lambda t: drop(t, "entity.py", "DreameVacuumEntity._localized_name"))
