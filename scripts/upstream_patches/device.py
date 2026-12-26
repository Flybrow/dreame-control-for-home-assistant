"""Pilote amont (dreame/device.py) : accusés de réception, relève, fin de tâche, changements de carte."""

from __future__ import annotations

from .tools import WORK, edit, regex_sub, replace_once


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
        # Robots sans « aller à » (D10 Plus) : ils y vont par une petite zone, dont le retour ne
        # compte pas comme un nettoyage. L'amont écartait ainsi TOUTES les zones : la fin d'un
        # vrai nettoyage de zone n'était jamais annoncée (constaté le 2026-12-21, D10 Plus).
        t = replace_once(
            t,
            "                not self.capability.cruising\n"
            "                and status == DreameVacuumStatus.BACK_HOME\n",
            "                not self.capability.cruising\n"
            "                and self.status.go_to_zone\n"
            "                and status == DreameVacuumStatus.BACK_HOME\n",
            "dreame/device.py",
        )
        # Sauvegarde impossible à télécharger : l'erreur donnait l'adresse signée du plan (journal,
        # interface) ; le nom du fichier suffit, comme dans l'erreur juste au-dessus.
        t = replace_once(
            t,
            'raise InvalidActionException(key="map_recovery_failed", error=f"download {map_url}")\n',
            'raise InvalidActionException(key="map_recovery_failed", error=f"download {object_name}")\n',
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

    edit(WORK / "dreame" / "device.py", lambda t: robot_answers(connection(refused_map_changes(end_task_once(fn(t))))))


def connection(t: str) -> str:
    """Connexion au cloud et au robot : session perdue, liste d'appareils muette, déchargement."""
    where = "dreame/device.py"
    # Session refusée par un cloud qui répond : l'amont ne se reconnectait que si le cloud ne
    # répondait plus, la carte restait figée jusqu'au rechargement. Un essai par minute au plus
    # (il en faisait un à chaque relevé, soit toutes les 3 à 10 s) ; 10 s après un échec pour un
    # robot joint par le compte seulement, sinon une coupure de quelques secondes le rendait
    # indisponible une minute. Identifiants refusés : plus aucun essai avant la reconnexion.
    t = replace_once(
        t,
        "        if not self.cloud_connected:\n"
        "            self.connect_cloud()\n"
        "\n"
        "        if not self.device_connected:\n",
        "        cloud = self._protocol.cloud\n"
        "        if cloud and not cloud.logged_in and not self.auth_failed and time.monotonic() >= self._next_login:\n"
        "            self.connect_cloud()\n"
        "            soon = self._protocol.prefer_cloud and not cloud.logged_in\n"
        "            self._next_login = time.monotonic() + (10 if soon else 60)\n"
        "\n"
        "        if not self.device_connected:\n",
        where,
    )
    t = replace_once(
        t,
        "        self._last_active: float = 0  # Last active state change time\n",
        "        self._last_active: float = 0  # Last active state change time\n"
        "        self._next_login: float = 0  # Next attempt to log in to the cloud, at the earliest\n",
        where,
    )
    # Liste d'appareils indisponible à la reconnexion : l'adresse du robot était remplacée par
    # rien, il restait indisponible jusqu'au rechargement alors qu'il répondait.
    t = replace_once(
        t,
        "                self.token, self.host = self._protocol.cloud.get_info(self.mac)\n",
        "                token, host = self._protocol.cloud.get_info(self.mac)\n"
        "                if self._ready and not (token and host):\n"
        "                    return  # No device list for now: the known address still holds\n"
        "                self.token, self.host = token, host\n",
        where,
    )
    # Intégration rechargée pendant une reconnexion : elle ouvrait un client MQTT (compte
    # Dreame) après le déchargement, qui restait connecté jusqu'au redémarrage de HA.
    t = replace_once(
        t,
        "        info = self._protocol.connect(self._message_callback, self._connected_callback)\n",
        "        info = self._protocol.connect(self._message_callback, self._connected_callback)\n"
        "        if self.disconnected:  # Unloaded meanwhile: close what was just opened\n"
        "            self._protocol.disconnect()\n"
        "            return\n",
        where,
    )
    # Historique : chaque nettoyage est rangé à sa minute. Un départ annulé puis relancé dans la
    # même minute faisait disparaître le vrai nettoyage ; le plus ancien garde ses secondes.
    t = regex_sub(
        t,
        r"(\n +)(list\[date\] = \{\n +ATTR_TIMESTAMP: history\.date\.timestamp\(\),\n)",
        r"\1if date in list:\1    date = f'{date}:{history.date.second:02d}'\1\2",
        where,
        2,
    )
    # Fin de tâche : toutes les cartes de l'historique étaient copiées en profondeur (environ 2 s
    # de calcul) pour n'en lire que les noms.
    return replace_once(
        t,
        "                        for k, v in copy.deepcopy(self.status._history_map_data).items():\n",
        "                        for k in list(self.status._history_map_data):\n",
        where,
    )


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
    # HA redémarré pendant un nettoyage : le premier relevé en montre un déjà commencé. Sans cela,
    # sa fin n'était pas annoncée, ni l'historique relu.
    t = replace_once(
        t,
        "        if previous_task_status is not None:\n"
        "            if previous_task_status in DreameVacuumTaskStatus._value2member_map_:\n",
        "        if previous_task_status is None:\n"
        "            self.status.cleanup_started = self.status.started and not (\n"
        "                self.status.fast_mapping or self.status.cruising\n"
        "            )\n"
        "        else:\n"
        "            if previous_task_status in DreameVacuumTaskStatus._value2member_map_:\n",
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
    # Reprise d'un nettoyage en pause : « nettoyage » est noté ici sans passer par _update_status.
    t = replace_once(
        t,
        "        elif self.status.paused and not self.status.cruising:\n"
        "            self._update_property(DreameVacuumProperty.STATUS, DreameVacuumStatus.CLEANING.value)\n",
        "        elif self.status.paused and not self.status.cruising:\n"
        "            self._ignore_older_readings(True)\n"
        "            self._update_property(DreameVacuumProperty.STATUS, DreameVacuumStatus.CLEANING.value)\n",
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


def robot_answers(t: str) -> str:
    """Résultat d'une sauvegarde ou d'une restauration de carte (attendu par control/robot_ops.py).

    L'état du pilote ne suffit pas : il y note lui-même « en cours » avant l'envoi, et un résultat
    que le robot efface dès qu'il l'a donné n'y reste qu'un instant. Ce que le robot répond
    (relevés et messages) est aussi gardé tel quel, pour les seules propriétés attendues."""
    where = "dreame/device.py"
    t = replace_once(
        t,
        "        self._property_update_callback = {}\n"
        "        self._update_timer: RestartableTimer = None  # Update schedule timer\n",
        "        self._property_update_callback = {}\n"
        "        self._answers: dict[int, Any] = {}  # Values answered by the robot, for the awaited properties\n"
        "        self._update_timer: RestartableTimer = None  # Update schedule timer\n",
        where,
    )
    return replace_once(
        t,
        '            if prop["code"] == 0 and "value" in prop:\n'
        '                value = prop["value"]\n',
        '            if prop["code"] == 0 and "value" in prop:\n'
        '                value = prop["value"]\n'
        "                self._answers.get(did, []).append(value)\n",
        where,
    )


def refused_map_changes(t: str) -> str:
    """Changement de carte refusé par le robot : étage, suppression, nouvelle carte gardée ou non.

    L'amont modifie sa copie de la carte, puis envoie l'ordre. Refusé ou sans réponse,
    l'interface montrait l'étage demandé alors que le robot restait sur l'autre (les zones
    dessinées partaient sur le mauvais étage), et la décision sur une nouvelle carte ne pouvait
    plus être refaite. L'ordre part maintenant d'abord ; la copie suit s'il est accepté. Copie
    impossible (carte en direct pas encore reçue, au démarrage) : le robot a accepté, ce n'est
    pas un échec ; la prochaine carte lue montrera le changement."""
    where = "dreame/device.py"
    t = replace_once(
        t,
        "    def set_selected_map(self, map_id: int) -> dict[str, Any] | None:\n",
        "    def _change_map(self, parameters: dict[str, Any], change: str, *args) -> dict[str, Any] | None:\n"
        '        """Envoie un changement de carte ; la copie locale ne suit que si le robot l\'accepte."""\n'
        "        response = self.update_map_data(parameters)\n"
        "        if response and self._map_manager:\n"
        "            try:\n"
        "                getattr(self._map_manager.editor, change)(*args)\n"
        "            except Exception as ex:\n"
        '                _LOGGER.warning("%s accepted by the robot, shown with its next map: %s", change, ex)\n'
        "                self._map_manager.request_next_map_list()\n"
        "            self._property_changed(False)\n"
        "        return response\n"
        "\n"
        "    def set_selected_map(self, map_id: int) -> dict[str, Any] | None:\n",
        where,
    )
    t = replace_once(
        t,
        "            self._map_manager.editor.set_selected_map(map_id)\n"
        "        self._map_select_time = time.time()\n"
        '        return self.update_map_data({"sm": {}, "mapid": map_id})\n',
        "        self._map_select_time = time.time()\n"
        '        return self._change_map({"sm": {}, "mapid": map_id}, "set_selected_map", map_id)\n',
        where,
    )
    t = replace_once(
        t,
        "                    map_id = self._map_manager.selected_map.map_id\n"
        "                self._map_manager.editor.delete_map(map_id)\n"
        "            else:\n"
        "                if self._map_manager.selected_map and map_id == self._map_manager.selected_map.map_id:\n"
        "                    self._map_manager.editor.delete_map()\n"
        "                else:\n"
        "                    self._map_manager.editor.delete_map(map_id)\n"
        '        parameters = {"cm": {}}\n'
        "        if map_id:\n"
        '            parameters["mapid"] = map_id\n'
        "        return self.update_map_data(parameters)\n",
        "                    map_id = self._map_manager.selected_map.map_id\n"
        "                deleted = map_id\n"
        "            elif self._map_manager.selected_map and map_id == self._map_manager.selected_map.map_id:\n"
        "                deleted = None  # All the local maps\n"
        "            else:\n"
        "                deleted = map_id\n"
        "        else:\n"
        "            deleted = map_id\n"
        '        parameters = {"cm": {}}\n'
        "        if map_id:\n"
        '            parameters["mapid"] = map_id\n'
        '        return self._change_map(parameters, "delete_map", deleted)\n',
        where,
    )
    # Restauration acceptée par le robot : le fichier de la version peut manquer ou être illisible
    # (cloud muet). Seul l'affichage en dépend : ce n'est pas un échec, la vraie carte est relue.
    t = replace_once(
        t,
        "                    self._map_manager.editor.restore_map(recovery_map_info)\n",
        "                    try:\n"
        "                        self._map_manager.editor.restore_map(recovery_map_info)\n"
        "                    except Exception as ex:\n"
        '                        _LOGGER.warning("Restored map can not be displayed yet: %s", ex)\n'
        "                        self._map_manager.request_next_map_list()\n",
        where,
    )
    for change, value in (("save_temporary_map", 5), ("discard_temporary_map", 0)):
        t = replace_once(
            t,
            "            if self._map_manager:\n"
            f"                self._map_manager.editor.{change}()\n"
            f'            return self.update_map_data({{"cw": {value}}})\n',
            f'            return self._change_map({{"cw": {value}}}, "{change}")\n',
            where,
        )
    return replace_once(
        t,
        "            if self._map_manager:\n"
        "                self._map_manager.editor.replace_temporary_map(map_id)\n"
        '            parameters = {"cw": 1}\n'
        "            if map_id:\n"
        '                parameters["mapid"] = map_id\n'
        "            return self.update_map_data(parameters)\n",
        '            parameters = {"cw": 1}\n'
        "            if map_id:\n"
        '                parameters["mapid"] = map_id\n'
        '            return self._change_map(parameters, "replace_temporary_map", map_id)\n',
        where,
    )
