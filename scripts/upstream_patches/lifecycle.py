"""Cycle de vie : chargement, déchargement, arrêt de Home Assistant.

Chaque connexion au robot est fermée (déchargement, chargement interrompu, arrêt de HA) et un échec ne
laisse ni écoute ni fil derrière lui. Coordinateur rangé dans `entry.runtime_data`, comme le demande HA."""

from __future__ import annotations

from .tools import WORK, edit, replace_once

PLATFORMS = ("binary_sensor", "button", "camera", "number", "select", "sensor", "switch", "time", "vacuum")


def patch_init() -> None:
    """Mise en place : notre paquet `control`, importé avec l'intégration. HA la charge hors de la boucle
    d'événements : importé dans une fonction, il y serait lu fichier par fichier."""

    def fn(t: str) -> str:
        where = "__init__.py"
        t = replace_once(
            t,
            "from homeassistant.const import Platform\n",
            "from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform\n",
            where,
        )
        t = replace_once(
            t,
            "from .coordinator import DreameVacuumDataUpdateCoordinator\n",
            "from .coordinator import DreameVacuumDataUpdateCoordinator\n"
            "from .control import (\n"
            "    async_remove_entry_control,\n"
            "    async_setup_control,\n"
            "    async_setup_entry_control,\n"
            "    async_unload_entry_control,\n"
            ")\n",
            where,
        )
        t = replace_once(
            t,
            '    """Set up the Dreame Vacuum integration."""\n',
            '    """Set up the Dreame Vacuum integration."""\n    await async_setup_control(hass)\n',
            where,
        )
        # Arrêt de HA : l'amont ne fermait rien, le serveur MQTT voyait une coupure.
        t = replace_once(
            t,
            "    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator\n",
            "    entry.runtime_data = coordinator\n"
            "    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, coordinator.async_stop))\n",
            where,
        )
        t = replace_once(
            t,
            "    entry.async_on_unload(entry.add_update_listener(update_listener))\n",
            "    entry.async_on_unload(entry.add_update_listener(update_listener))\n\n"
            "    await async_setup_entry_control(hass, entry)\n",
            where,
        )
        # Après le déchargement des plateformes : si celui-ci échoue, l'appareil reste complet.
        t = replace_once(
            t,
            "        coordinator: DreameVacuumDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]\n"
            "        if coordinator._unsub_dispatcher:\n"
            "            coordinator._unsub_dispatcher()\n"
            "            coordinator._unsub_dispatcher = None\n"
            "        coordinator._device.listen(None)\n"
            "        coordinator._device.listen_error(None)\n"
            "        try:\n"
            "            await hass.async_add_executor_job(coordinator._device.disconnect)\n"
            "        finally:\n"
            "            coordinator._device = None\n"
            "            hass.data[DOMAIN].pop(entry.entry_id, None)\n",
            "        async_unload_entry_control(hass, entry)\n"
            "        await entry.runtime_data.async_shutdown()\n",
            where,
        )
        # Appareil supprimé : réglages et historique Dreame Control supprimés aussi.
        t = replace_once(
            t,
            '    """Handle removal of a Dreame Vacuum config entry."""\n',
            '    """Handle removal of a Dreame Vacuum config entry."""\n'
            "    await async_remove_entry_control(hass, entry)\n",
            where,
        )
        # L'amont cachait l'avertissement de HA sur ses propres messages trop nombreux (filtre posé
        # sur le journal du cœur) et tous ceux de python-miio. Ses messages passent en débogage
        # (quiet_logs) : il n'y a plus rien à cacher.
        t = replace_once(
            t,
            'warnings.filterwarnings("ignore", category=Warning, module="miio")\n'
            "\n"
            "## Info logs during init are needed for debugging, suppress the HA warning instead of logging less\n"
            'logging.getLogger("homeassistant.util.logging").addFilter(\n'
            "    lambda record: not (\n"
            "        isinstance(record.args, tuple)\n"
            "        and record.args\n"
            '        and "logging too frequently" in str(record.msg)\n'
            "        and str(record.args[0]).startswith(__package__)\n"
            "    )\n"
            ")\n\n",
            "",
            where,
        )
        return replace_once(t, "import logging\nimport warnings\n", "", where)

    edit(WORK / "__init__.py", fn)


def patch_runtime_data() -> None:
    """Plateformes : le coordinateur de l'entrée, et des écoutes retirées avec elle."""
    for platform in PLATFORMS:
        edit(
            WORK / f"{platform}.py",
            lambda t, where=f"{platform}.py": replace_once(
                t,
                "    coordinator: DreameVacuumDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]\n",
                "    coordinator: DreameVacuumDataUpdateCoordinator = entry.runtime_data\n",
                where,
            ),
        )
    edit(
        WORK / "diagnostics.py",
        lambda t: replace_once(
            t,
            "    coordinator = (hass.data.get(DOMAIN) or {}).get(entry.entry_id)\n",
            '    coordinator = getattr(entry, "runtime_data", None)  # Absent when the robot was never reached\n',
            "diagnostics.py",
        ),
    )
    for platform, listener in (
        ("button", "update_buttons"),
        ("camera", "update_map_cameras"),
        ("number", "update_segment_numbers"),
        ("select", "update_segment_selects"),
    ):
        edit(
            WORK / f"{platform}.py",
            lambda t, listener=listener, where=f"{platform}.py": replace_once(
                t,
                f"coordinator.async_add_listener({listener})\n",
                f"entry.async_on_unload(coordinator.async_add_listener({listener}))\n",
                where,
            ),
        )


def released_with_the_entry(t: str) -> str:
    """Une seule façon de quitter le robot (`async_shutdown`), que HA appelle au déchargement comme
    après un chargement raté. L'amont laissait connecté un robot dont une plateforme avait échoué ;
    chaque nouvel essai ouvrait une connexion de plus."""
    where = "coordinator.py"
    t = replace_once(
        t,
        "        super().__init__(hass, LOGGER, name=DOMAIN)\n",
        "        super().__init__(hass, LOGGER, config_entry=entry, name=DOMAIN)\n",
        where,
    )
    release = (
        "            if self._unsub_dispatcher:\n"
        "                self._unsub_dispatcher()\n"
        "                self._unsub_dispatcher = None\n"
        "\n"
        "            if self._device is not None:\n"
        "                self._device.listen(None)\n"
        "                self._device.listen_error(None)\n"
        "                try:\n"
        "                    await self.hass.async_add_executor_job(self._device.disconnect)\n"
        "                except Exception:\n"
        "                    pass\n"
        "                finally:\n"
        "                    self._device = None\n"
        "\n"
        "            cause = exc.__cause__\n"
    )
    t = replace_once(t, release, "            await self.async_shutdown()\n            cause = exc.__cause__\n", where)
    return replace_once(
        t,
        "    async def _async_update_data(self) -> DreameVacuumDevice:\n",
        "    async def _async_disconnect(self, device: DreameVacuumDevice) -> None:\n"
        '        """Close the connections to the robot, without a last update of the entities."""\n'
        "        device.listen(None)\n"
        "        device.listen_error(None)\n"
        "        try:\n"
        "            await self.hass.async_add_executor_job(device.disconnect)\n"
        "        except Exception:\n"
        '            LOGGER.warning("Error while disconnecting", exc_info=True)\n'
        "\n"
        "    async def async_shutdown(self) -> None:\n"
        '        """Leave the robot: entry unloaded, or not loaded in the end."""\n'
        "        await super().async_shutdown()\n"
        "        if self._unsub_dispatcher:\n"
        "            self._unsub_dispatcher()\n"
        "            self._unsub_dispatcher = None\n"
        "        device, self._device = self._device, None\n"
        "        if device is not None:\n"
        "            await self._async_disconnect(device)\n"
        "\n"
        "    async def async_stop(self, _event: Event) -> None:\n"
        '        """Home Assistant stops: the entities keep the last known state of the robot."""\n'
        "        if self._device is not None:\n"
        "            await self._async_disconnect(self._device)\n"
        "\n"
        "    async def _async_update_data(self) -> DreameVacuumDevice:\n",
        where,
    )


def one_failure_is_not_the_end(t: str) -> str:
    """Relevé complet du robot : au chargement, puis à chaque « Mettre à jour l'entité »
    (`homeassistant.update_entity`), ce que l'amont ne savait pas.

    - Un échec y déconnectait le robot pour de bon : une automatisation qui rafraîchit ses entités
      pendant que le robot est hors du Wi-Fi les mettait toutes en erreur jusqu'au rechargement.
    - Compte refusé : le robot qui répond sur le réseau local reste utilisable, comme en cours de
      route ; HA demande la reconnexion en même temps. Éteint, ou joint par le compte, il l'attend :
      HA renverrait sinon le mot de passe refusé à chaque nouvel essai, jusqu'au blocage du compte.
    - Robot éteint au démarrage : HA le dit en une ligne et réessaie. L'amont écrivait en plus la
      trace complète, à chaque essai."""
    where = "coordinator.py"
    t = replace_once(t, "import traceback\n", "", where)
    t = replace_once(
        t,
        '        """Handle device update. This function is only called once when the integration is added to Home Assistant."""\n',
        '        """Ask the robot for everything: when the entry is loaded, then on homeassistant.update_entity."""\n',
        where,
    )
    t = replace_once(
        t,
        "            if self._device.auth_failed:\n"
        '                self.raise_error(None, ConfigEntryAuthFailed, "authentication_failed")\n'
        "            self._device.schedule_update()\n",
        "            if self._device.auth_failed:\n"
        "                if self._device._protocol.prefer_cloud:\n"
        '                    self.raise_error(None, ConfigEntryAuthFailed, "authentication_failed")\n'
        "                self._entry.async_start_reauth(self.hass)\n"
        "            self._device.schedule_update()\n",
        where,
    )
    return replace_once(
        t,
        "        except BaseException as ex:\n"
        "            auth_failed = self._device.auth_failed if self._device is not None else False\n"
        "            if not auth_failed:\n"
        '                LOGGER.warning("Integration start failed: %s", traceback.format_exc())\n'
        "\n"
        "            if self._device is not None:\n"
        "                self._device.listen(None)\n"
        "                self._device.listen_error(None)\n"
        "                try:\n"
        "                    await self.hass.async_add_executor_job(self._device.disconnect)\n"
        "                except Exception:\n"
        '                    LOGGER.exception("Integration start failed to disconnect the device")\n'
        "                finally:\n"
        "                    self._device = None\n"
        "\n"
        "            if self._unsub_dispatcher:\n"
        "                self._unsub_dispatcher()\n"
        "                self._unsub_dispatcher = None\n"
        "\n"
        "            if not isinstance(ex, Exception):\n"
        "                raise\n"
        "\n"
        "            if auth_failed:\n",
        "        except Exception as ex:\n"
        '            LOGGER.debug("Update failed", exc_info=True)\n'
        "            if self._device is not None and self._device.auth_failed:\n",
        where,
    )


def translations_without_the_coordinator(t: str) -> str:
    """Traduction des erreurs du pilote : par une fonction. L'amont gardait dans une variable de classe
    la méthode du dernier coordinateur, donc tout son robot, même supprimé."""
    where = "coordinator.py"
    t = replace_once(
        t,
        "            DeviceException.localize = self.localize\n",
        "            DeviceException.localize = functools.partial(localize, self.hass)\n",
        where,
    )
    body = (
        "        for language in (self.hass.config.language, \"en\"):\n"
        "            node = _locale_cache.get(language)\n"
        "            parts = path.split(\".\")\n"
        "            for part in parts:\n"
        "                if not isinstance(node, dict):\n"
        "                    node = None\n"
        "                    break\n"
        "                node = node.get(part)\n"
        "            if node:\n"
        "                return node\n"
        "        return default\n"
    )
    t = replace_once(t, body, "        return localize(self.hass, path, default)\n", where)
    function = "".join(line[4:] + "\n" for line in body.replace("self.hass.", "hass.").splitlines())
    return replace_once(
        t,
        "\n\nclass DreameVacuumDataUpdateCoordinator(",
        "\n\ndef localize(hass: HomeAssistant, path: str, default: str = None) -> str:\n"
        '    """Text of the translation files, in the language of Home Assistant, else in English."""\n'
        f"{function}"
        "\n\nclass DreameVacuumDataUpdateCoordinator(",
        where,
    )


def changed_language_read_once(t: str) -> str:
    """Langue de HA changée : toutes les entités (plus de cent) redemandent les textes au même moment, et
    l'amont relisait le fichier pour chacune. La première le lit, les autres l'attendent."""
    where = "coordinator.py"
    t = replace_once(
        t,
        "        self._completion_announced = False\n",
        "        self._completion_announced = False\n        self._locale_lock = asyncio.Lock()\n",
        where,
    )
    load = (
        "        await asyncio.gather(\n"
        '            *(load(language) for language in {hass.config.language, "en"} if language not in _locale_cache)\n'
        "        )\n"
    )
    waiting = "        async with self._locale_lock:\n" + "".join(f"    {line}\n" for line in load.splitlines())
    return replace_once(t, load, waiting, where)


def patch_lifecycle() -> None:
    patch_runtime_data()

    def fn(t: str) -> str:
        t = replace_once(
            t,
            "from homeassistant.core import HomeAssistant, callback\n",
            "from homeassistant.core import Event, HomeAssistant, callback\n",
            "coordinator.py",
        )
        for change in (
            released_with_the_entry,
            one_failure_is_not_the_end,
            translations_without_the_coordinator,
            changed_language_read_once,
        ):
            t = change(t)
        return t

    edit(WORK / "coordinator.py", fn)
