"""Fichiers de l'intégration amont : domaine, vues HTTP, actions, boutons, capteurs, entités."""

from __future__ import annotations

import re

from .tools import DOMAIN, OVERLAY, UPSTREAM_DOMAIN, WORK, edit, fail, regex_sub, replace_once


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
        return blur_off_loop(compress_off_loop(t))

    edit(WORK / "camera.py", fn)


def blur_off_loop(t: str) -> str:
    """Carte floutée d'un robot déconnecté : calculée quand un écran la demande, dans
    l'exécuteur. Elle l'était dans la boucle d'événements à chaque coupure (0,1 s sur un PC)."""
    t = replace_once(
        t,
        "            self._state = STATE_UNAVAILABLE\n"
        "            self._image = self._default_map_image\n",
        "            self._state = STATE_UNAVAILABLE\n"
        "            self._image = None  # Drawn on demand (async_camera_image)\n",
        "camera.py",
    )
    t = replace_once(
        t,
        "        if self.device and self._image and not self.device.cloud_connected:\n",
        "        if self.device and not self.device.cloud_connected:\n",
        "camera.py",
    )
    return replace_once(
        t,
        "            finally:\n"
        "                self._should_poll = True\n"
        "        return self._image\n",
        "            finally:\n"
        "                self._should_poll = True\n"
        "        if self._image is None and self._render_task is not None and not self._render_task.done():\n"
        "            await asyncio.shield(self._render_task)  # Being drawn for another request\n"
        "        if self._image is None:\n"
        "            image = await self.coordinator.hass.async_add_executor_job(lambda: self._default_map_image)\n"
        "            if self._image is None:  # The map may be back meanwhile\n"
        "                self._image = image\n"
        "        return self._image\n",
        "camera.py",
    )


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
        return t.rstrip("\n") + "\n" + own

    edit(WORK / "services.yaml", fn)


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
