"""Fichiers de l'intégration amont : domaine, boutons, capteurs, listes de choix, aspirateur, entités."""

from __future__ import annotations

from .tools import DOMAIN, UPSTREAM_DOMAIN, WORK, drop, edit, replace_once


def patch_const() -> None:
    edit(WORK / "const.py", lambda t: replace_once(t, f'DOMAIN = "{UPSTREAM_DOMAIN}"', f'DOMAIN = "{DOMAIN}"', "const.py"))


def with_ours(t: str, module: str, name: str, where: str) -> str:
    """Plateforme amont qui ajoute aussi nos entités (control/) : importées avec elle."""
    line = "from .coordinator import DreameVacuumDataUpdateCoordinator\n"
    return replace_once(t, line, f"from .control.{module} import {name}\n{line}", where)


def patch_button() -> None:
    """Un bouton par zone de nettoyage nommée (control/zone_buttons.py)."""

    def fn(t: str) -> str:
        t = with_ours(t, "zone_buttons", "async_setup_zone_buttons", "button.py")
        return replace_once(
            t,
            "    if coordinator.device.capability.shortcuts:\n"
            "        update_buttons = partial(async_update_buttons, coordinator, {}, async_add_entities)\n",
            "    await async_setup_zone_buttons(hass, entry, coordinator, async_add_entities)\n\n"
            "    if coordinator.device.capability.shortcuts:\n"
            "        update_buttons = partial(async_update_buttons, coordinator, {}, async_add_entities)\n",
            "button.py",
        )

    edit(WORK / "button.py", fn)


def patch_sensor() -> None:
    """Prochain nettoyage programmé, pour tous les utilisateurs (control/next_cleaning.py)."""

    def fn(t: str) -> str:
        t = with_ours(t, "next_cleaning", "async_setup_next_cleaning_sensor", "sensor.py")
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
            "    await async_setup_next_cleaning_sensor(hass, entry, coordinator, async_add_entities)\n",
            "sensor.py",
        )

    edit(WORK / "sensor.py", fn)


def patch_select() -> None:
    """Listes de choix : les vrais choix restent connus pendant qu'un réglage est indisponible.

    L'amont les remplaçait par « unavailable » jusqu'au relevé suivant. Une automatisation qui
    coupe « par pièce » puis choisit la puissance était donc refusée par Home Assistant (choix
    absent de la liste) alors que le réglage était de nouveau utilisable : elle s'arrêtait là,
    sans nettoyer. Les éditeurs, eux, proposaient « unavailable » comme seul choix.

    Choix suivant, précédent, premier, dernier : ceux de HA, qui se les réserve. Ceux de l'amont
    échouaient sans choix en cours. `enabled` aussi (l'amont y cachait une pièce disparue)."""

    def fn(t: str) -> str:
        t = replace_once(
            t,
            "\n\nclass DreameVacuumSelectEntity(DreameVacuumEntity, SelectEntity):\n",
            "\n\ndef _choices(entity) -> list[str]:\n"
            '    """Real choices of a setting, even while it is not available."""\n'
            "    try:\n"
            "        options = entity.entity_description.options(entity)\n"
            "    except Exception:\n"
            "        if entity.available:\n"
            "            raise\n"
            "        options = None\n"
            "    return options if options or entity.available else [STATE_UNAVAILABLE]\n"
            "\n\nclass DreameVacuumSelectEntity(DreameVacuumEntity, SelectEntity):\n",
            "select.py",
        )
        for description in ("description", "self.entity_description"):
            t = replace_once(
                t,
                "        if not self.available:\n"
                "            self._attr_options = [STATE_UNAVAILABLE]\n"
                f"        elif {description}.options is not None:\n"
                f"            self._attr_options = {description}.options(self)\n",
                f"        if {description}.options is not None:\n"
                "            self._attr_options = _choices(self)\n"
                "        elif not self.available:\n"
                "            self._attr_options = [STATE_UNAVAILABLE]\n",
                "select.py",
            )
        # Réglages d'une pièce : même règle, tant que la pièce existe.
        t = replace_once(
            t,
            "        if not self._options_available:\n"
            "            self._attr_options = [STATE_UNAVAILABLE]\n"
            "        elif self.segment:\n"
            '            if description.name == "":\n'
            "                self._attr_options = list(self._segment_name_list)\n"
            "            elif description.options is not None:\n"
            "                self._attr_options = description.options(self)\n"
            "            self._attr_current_option = self.native_value\n",
            "        if self.segment:\n"
            '            if description.name == "":\n'
            "                self._names = self._segment_name_list\n"
            "                self._attr_options = list(self._names)\n"
            "            elif description.options is not None:\n"
            "                self._attr_options = _choices(self)\n"
            "            if self._options_available:\n"
            "                self._attr_current_option = self.native_value\n"
            "        elif not self._options_available:\n"
            "            self._attr_options = [STATE_UNAVAILABLE]\n",
            "select.py",
        )
        # Nom choisi : lu dans la liste affichée. L'amont la refaisait à l'instant du choix, et refusait un nom
        # affiché qu'une autre pièce venait de prendre (le robot le numérote : « Salon 2 »).
        t = replace_once(
            t,
            "        value_int_fn=lambda value, entity: next(\n"
            "            (type for name, type in entity._segment_name_list.items() if name == value),\n"
            "            None,\n"
            "        ),\n",
            "        value_int_fn=lambda value, entity: entity._names.get(value),\n",
            "select.py",
        )
        return replace_once(
            t,
            "            if not self.segment or not available:\n"
            "                self._attr_options = [STATE_UNAVAILABLE]\n"
            "                self._attr_current_option = STATE_UNAVAILABLE\n"
            "            else:\n"
            '                if self.entity_description.name == "":\n'
            "                    self._attr_options = list(self._segment_name_list)\n"
            "                elif self.entity_description.options is not None:\n"
            "                    self._attr_options = self.entity_description.options(self)\n"
            "                self._attr_current_option = self.native_value\n",
            "            if not self.segment:\n"
            "                self._attr_options = [STATE_UNAVAILABLE]\n"
            '            elif self.entity_description.name == "":\n'
            "                self._names = self._segment_name_list\n"
            "                self._attr_options = list(self._names)\n"
            "            elif self.entity_description.options is not None:\n"
            "                self._attr_options = _choices(self)\n"
            "            self._attr_current_option = (\n"
            "                self.native_value if self.segment and available else STATE_UNAVAILABLE\n"
            "            )\n",
            "select.py",
        )

    edit(WORK / "select.py", fn)
    walk = ("async_select_index", "async_offset_index", "async_first", "async_last", "async_next", "async_previous")
    classes = ("DreameVacuumSelectEntity", "DreameVacuumSegmentSelectEntity")
    names = [f"{cls}.{name}" for cls in classes for name in walk]
    edit(WORK / "select.py", lambda t: drop(t, "select.py", *names, "DreameVacuumSegmentSelectEntity.enabled"))


def patch_vacuum() -> None:
    def fn(t: str) -> str:
        # Fonction principale de son appareil : HA lui en donne le nom. L'amont y mettait celui de
        # l'appareil précédé d'une espace, que HA ajoute au premier : « Robot  Robot », et les commandes
        # vocales ne trouvaient pas « Robot ».
        t = replace_once(
            t,
            "        self._attr_name = (\n"
            '            f" {coordinator.device.name}"  ## Add whitespace to display entity on top at the device '
            "configuration page\n"
            "        )\n"
            "        self._attr_has_entity_name = False\n",
            "        self._attr_name = None  # Main feature of the device: has its name\n",
            "vacuum.py",
        )
        # Fonction que HA dit abandonnée, mais que sa fiche de l'aspirateur teste encore (interface
        # 20260930.5, more-info-vacuum) avant de montrer l'état détaillé.
        t = replace_once(
            t,
            "            | VacuumEntityFeature.STATUS\n",
            "            | VacuumEntityFeature.STATUS  # The dialog of the vacuum still needs it to show the status attribute\n",
            "vacuum.py",
        )
        # Home Assistant n'a pas de classe d'appareil pour les aspirateurs.
        t = replace_once(t, "        self._attr_device_class = DOMAIN\n", "", "vacuum.py")
        # Commande brute (vacuum.send_command) : mêmes droits que vacuum_set_property.
        t = replace_once(
            t,
            "from .recorder import VACUUM_UNRECORDED_ATTRIBUTES\n",
            "from .recorder import VACUUM_UNRECORDED_ATTRIBUTES\nfrom .control.admin_services import check_admin\n",
            "vacuum.py",
        )
        return replace_once(
            t,
            '        """Send a command to a vacuum cleaner."""\n'
            '        await self._try_command("Unable to call send_command: %s", self.device.send_command, command, params)\n',
            '        """Send a command to a vacuum cleaner."""\n'
            "        await check_admin(self.hass, self._context)\n"
            '        await self._try_command("Unable to call send_command: %s", self.device.send_command, command, params)\n',
            "vacuum.py",
        )

    edit(WORK / "vacuum.py", fn)


def failure_is_an_error(t: str) -> str:
    """Commande refusée ou sans réponse : une erreur de l'action, dans tous les cas (voir refusals.py pour
    ce que le pilote en dit). L'amont la taisait quand les derniers relevés avaient échoué aussi, et
    l'écrivait en plus dans le journal quand il la rendait."""
    t = replace_once(
        t,
        "from .const import DOMAIN, LOGGER\n",
        "from .const import DOMAIN, LOGGER\nfrom .control.robot_ops import answered\n",
        "entity.py",
    )
    t = replace_once(
        t,
        "\n\ndef remove_entities(",
        "from .dreame.exceptions import CommandFailedException\n\n\ndef remove_entities(",
        "entity.py",
    )
    return replace_once(
        t,
        "    async def _try_command(self, mask_error, func, *args, **kwargs) -> bool:\n"
        '        """Call a vacuum command handling error messages."""\n'
        "        if not self.device.device_connected:\n"
        "            self._raise_error(DeviceUnavailableException())\n"
        "\n"
        "        try:\n"
        "            await self.hass.async_add_executor_job(partial(func, *args, **kwargs))\n"
        "            return True\n"
        "        except InvalidActionException as exc:\n"
        "            LOGGER.error(mask_error, exc)\n"
        "            self._raise_error(exc)\n"
        "        except DeviceException as exc:\n"
        "            if self.device.available:\n"
        "                self._raise_error(exc)\n"
        "            return False\n",
        "    async def _try_command(self, mask_error, func, *args, **kwargs) -> None:\n"
        '        """Call a vacuum command handling error messages."""\n'
        "        if not self.device.device_connected:\n"
        "            self._raise_error(DeviceUnavailableException())\n"
        "\n"
        "        try:\n"
        "            if not await answered(self.hass, func, *args, **kwargs):\n"
        "                raise CommandFailedException()\n"
        "        except DeviceException as exc:\n"
        "            LOGGER.debug(mask_error, exc)\n"
        "            self._raise_error(exc)\n",
        "entity.py",
    )


def our_entities_kept(t: str) -> str:
    """Nettoyage du registre au démarrage : l'amont retire les entités qu'il ne connaît pas. Les nôtres
    (boutons des zones de nettoyage nommées, prochain nettoyage) étaient supprimées puis recréées à
    chaque démarrage, comme les réglages d'une pièce dont l'utilisateur avait changé l'identifiant :
    reconnues maintenant à leur identifiant unique, qui ne change jamais."""
    return replace_once(
        t,
        '            and ("_map_" not in entity_id or domain == "button")\n'
        '            and "_room_" not in entity_id\n'
        '            and "_shortcut_" not in entity_id\n'
        "        ):\n",
        '            and ("_map_" not in entry.unique_id or domain == "button")\n'
        '            and not any(p in entry.unique_id for p in ("_room_", "_shortcut_", "_cleaning_zone_", "_next_cleaning"))\n'
        "        ):\n",
        "entity.py",
    )


def patch_entity() -> None:
    edit(WORK / "entity.py", lambda t: failure_is_an_error(our_entities_kept(t)))
