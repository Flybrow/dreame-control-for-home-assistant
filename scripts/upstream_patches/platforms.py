"""Fichiers de l'intégration amont : domaine, journaux, actions, boutons, capteurs, entités."""

from __future__ import annotations

import re

from .tools import DOMAIN, OVERLAY, UPSTREAM_DOMAIN, WORK, drop, edit, fail, regex_sub, replace_once


def patch_const() -> None:
    edit(WORK / "const.py", lambda t: replace_once(t, f'DOMAIN = "{UPSTREAM_DOMAIN}"', f'DOMAIN = "{DOMAIN}"', "const.py"))


def quiet_logs() -> None:
    """Messages de suivi du pilote en débogage, comme le demande HA : « info » est réservé à ce qui
    s'adresse à l'utilisateur. Plus de 200 en 5 minutes déclenchaient son avertissement."""
    total = 0
    for name in ("coordinator.py", "dreame/device.py", "dreame/map.py", "dreame/protocol.py"):
        path = WORK / name
        text = path.read_text(encoding="utf-8")
        total += len(re.findall(r"\b_?LOGGER\.info\(", text))
        path.write_text(re.sub(r"\b(_?LOGGER)\.info\(", r"\1.debug(", text), encoding="utf-8", newline="\n")
    if total < 50:
        fail(f"messages « info » du pilote : {total} trouvés, au moins 50 attendus")


def patch_services() -> None:
    # Cibles des actions : nos entités, sinon le sélecteur d'entité de l'éditeur reste vide.
    # Puis nos propres actions (overlay/services.yaml : zones de nettoyage nommées).
    own = (OVERLAY / "services.yaml").read_text(encoding="utf-8")

    def fn(t: str) -> str:
        t = regex_sub(t, rf"(?m)integration: {UPSTREAM_DOMAIN}$", f"integration: {DOMAIN}", "services.yaml", 10)
        # Carte à supprimer : numéro obligatoire (voir patch_vacuum).
        t = replace_once(
            t,
            "vacuum_delete_map:\n"
            "  target:\n"
            "    entity:\n"
            f"      integration: {DOMAIN}\n"
            "      domain: vacuum\n"
            "  fields:\n"
            "    map_id:\n"
            "      example: 14\n"
            "      required: false\n",
            "vacuum_delete_map:\n"
            "  target:\n"
            "    entity:\n"
            f"      integration: {DOMAIN}\n"
            "      domain: vacuum\n"
            "  fields:\n"
            "    map_id:\n"
            "      example: 14\n"
            "      required: true\n",
            "services.yaml",
        )
        # Champs acceptés mais pas proposés, et un consommable proposé sous un nom que l'action refuse.
        t = replace_once(
            t,
            "    velocity:\n",
            '    prompt:\n      example: "true"\n      required: false\n      selector:\n        boolean:\n    velocity:\n',
            "services.yaml",
        )
        t = replace_once(
            t,
            '    mop_temperature:\n      example: "[0,0,1,0,1]"\n',
            '    custom_mopping_route:\n      example: "[0,1,2,-1,0]"\n      required: false\n      selector:\n        object:\n'
            '    cleaning_route:\n      example: "[1,1,2,3,1]"\n      required: false\n      selector:\n        object:\n'
            '    mop_temperature:\n      example: "[0,0,1,0,1]"\n',
            "services.yaml",
        )
        t = replace_once(t, '            - "dirty_water_tank"\n', '            - "dirty_water_channel"\n', "services.yaml")
        return t.rstrip("\n") + "\n" + own

    edit(WORK / "services.yaml", fn)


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
    sans nettoyer. Les éditeurs, eux, proposaient « unavailable » comme seul choix."""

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
            "                self._attr_options = list(self._segment_name_list)\n"
            "            elif description.options is not None:\n"
            "                self._attr_options = _choices(self)\n"
            "            if self._options_available:\n"
            "                self._attr_current_option = self.native_value\n"
            "        elif not self._options_available:\n"
            "            self._attr_options = [STATE_UNAVAILABLE]\n",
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
            "                self._attr_options = list(self._segment_name_list)\n"
            "            elif self.entity_description.options is not None:\n"
            "                self._attr_options = _choices(self)\n"
            "            self._attr_current_option = (\n"
            "                self.native_value if self.segment and available else STATE_UNAVAILABLE\n"
            "            )\n",
            "select.py",
        )

    edit(WORK / "select.py", fn)


def patch_vacuum() -> None:
    """Actions destructrices réservées aux administrateurs (control/admin_services.py) : chaque
    action est enregistrée avec `guarded(nom, méthode)`, qui choisit selon la liste."""

    def fn(t: str) -> str:
        # Zones basses : le pilote refuse toujours de les modifier. Action retirée.
        t = regex_sub(
            t,
            r'    platform\.async_register_entity_service\(\n        "vacuum_set_low_lying_area",\n.*?\n    \)\n\n',
            "",
            "vacuum.py",
        )
        t = drop(t, "vacuum.py", "DreameVacuum.async_set_low_lying_area")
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
        # Carte à supprimer : numéro obligatoire. Annoncé facultatif, son absence donnait une
        # erreur incompréhensible (TypeError) ; on ne devine pas quelle carte supprimer.
        t = replace_once(
            t,
            '        "vacuum_delete_map",\n'
            "        {\n"
            '            vol.Optional("map_id"): cv.positive_int,\n',
            '        "vacuum_delete_map",\n'
            "        {\n"
            '            vol.Required("map_id"): cv.positive_int,\n',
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
    edit(WORK / "dreame" / "device.py", lambda t: drop(t, "dreame/device.py", "DreameVacuumDevice.set_low_lying_area"))


def failure_is_an_error(t: str) -> str:
    """Commande refusée ou sans réponse : une erreur de l'action, dans tous les cas. L'amont la taisait
    quand les derniers relevés avaient échoué aussi (l'action « réussissait »), et l'écrivait en plus
    dans le journal quand il la rendait."""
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
        "            await self.hass.async_add_executor_job(partial(func, *args, **kwargs))\n"
        "        except DeviceException as exc:\n"
        "            LOGGER.debug(mask_error, exc)\n"
        "            self._raise_error(exc)\n",
        "entity.py",
    )


def our_entities_kept(t: str) -> str:
    """Nettoyage du registre au démarrage : l'amont retire les entités qu'il ne connaît pas. Les nôtres
    (boutons des zones de nettoyage nommées, prochain nettoyage) étaient supprimées puis recréées à
    chaque démarrage (et perdues si leur recréation échouait)."""
    return replace_once(
        t,
        '            and "_shortcut_" not in entity_id\n        ):\n',
        '            and "_shortcut_" not in entity_id\n'
        '            and not any(p in (entry.unique_id or "") for p in ("_cleaning_zone_", "_next_cleaning"))\n'
        "        ):\n",
        "entity.py",
    )


def patch_entity() -> None:
    edit(WORK / "entity.py", lambda t: failure_is_an_error(our_entities_kept(t)))
