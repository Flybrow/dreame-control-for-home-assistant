"""Coordinateur amont : notifications et annonces de fin de nettoyage."""

from __future__ import annotations

from .tools import WORK, edit, regex_sub, replace_once


def patch_coordinator() -> None:
    def fn(t: str) -> str:
        # Notification « collecte de poussière non effectuée » : seulement quand l'état y passe
        # pendant que HA tourne. Au démarrage (valeur précédente inconnue), l'état d'un vidage
        # sauté la veille (plage Ne pas déranger) la recréait à chaque redémarrage.
        t = replace_once(
            t,
            "    def _dust_collection_changed(self, previous_value=None) -> None:\n"
            "        if self._device.status.auto_emptying_not_performed:\n",
            "    def _dust_collection_changed(self, previous_value=None) -> None:\n"
            "        if self._device.status.auto_emptying_not_performed and previous_value is not None:\n",
            "coordinator.py",
        )
        # Fin de nettoyage dans la cloche de HA : heure de fin, surface et durée sous le titre
        # (plusieurs « Nettoyage terminé » identiques ne se distinguaient pas) ; pas de
        # notification pour la fausse fin à 0 m² et 0 min du départ (comme sur le téléphone).
        # Une seule annonce par fin : quand le statut et la tâche changent dans le même relevé,
        # l'amont signale la fin deux fois (deux événements, et deux notifications si la seconde
        # change entre les deux). Un nouveau départ réarme l'annonce ; pas le retour à la base mis en
        # pause puis repris, où le robot redonne le nom de son ancienne tâche.
        t = replace_once(
            t,
            "        self._has_warning = False\n        self._has_temporary_map = None\n",
            "        self._has_warning = False\n"
            "        self._completion_announced = False\n"
            "        self._has_temporary_map = None\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "            if self._device.status.cleanup_completed:\n"
            "                self._create_persistent_notification(\n"
            "                    f\"### {self._localize_notification('cleanup_completed')}\", NOTIFICATION_ID_CLEANUP_COMPLETED\n"
            "                )\n",
            "            completed = self._device.status.cleanup_completed\n"
            "            announced = self._completion_announced\n"
            "            if announced and (completed or self._device.status.status.name in (\"BACK_HOME\", \"PAUSED\", \"ERROR\")):\n"
            "                return\n"
            "            self._completion_announced = completed\n"
            "            if completed:\n"
            "                from homeassistant.util import dt as dt_util\n"
            "\n"
            "                from .control.task_summary import finished_line, is_false_start\n"
            "\n"
            "                job = self._device.status.job or {}\n"
            "                area, minutes = job.get(\"cleaned_area\"), job.get(\"cleaning_time\")\n"
            "                if not is_false_start(area, minutes):\n"
            "                    self._create_persistent_notification(\n"
            "                        f\"### {self._localize_notification('cleanup_completed')}\\n\\n\"\n"
            "                        + finished_line(self.hass.config.language, area, minutes, dt_util.now()),\n"
            "                        NOTIFICATION_ID_CLEANUP_COMPLETED,\n"
            "                    )\n",
            "coordinator.py",
        )
        # Nettoyage vu d'abord en pause (lancé puis mis en pause depuis l'appli), ou dont le statut
        # arrive après la tâche (messages des comptes Dreame / Mova) : départ annoncé quand le robot
        # nettoie.
        t = replace_once(
            t,
            "            elif previous_value == 0 and not self._device.status.fast_mapping and not self._device.status.cruising:\n",
            "            elif (\n"
            "                (announced or previous_value == 0)\n"
            "                and not self._device.status.fast_mapping\n"
            "                and not self._device.status.cruising\n"
            "            ):\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "        self._device.listen(self._task_status_changed, DreameVacuumProperty.TASK_STATUS)\n",
            "        self._device.listen(self._task_status_changed, DreameVacuumProperty.TASK_STATUS)\n"
            "        self._device.listen(self._cleaning_again, DreameVacuumProperty.STATUS)\n",
            "coordinator.py",
        )
        t = replace_once(
            t,
            "    def _error_changed(self, previous_value=None) -> None:\n",
            "    def _cleaning_again(self, previous_value=None) -> None:\n"
            "        status = self._device.status\n"
            "        if self._completion_announced and not status.cleanup_completed and status.running and not status.returning:\n"
            "            self._task_status_changed(previous_value)\n"
            "\n"
            "    def _error_changed(self, previous_value=None) -> None:\n",
            "coordinator.py",
        )
        # Compte refusé (mot de passe changé, vérification redemandée) : l'amont rechargeait
        # l'intégration, et le robot devenait indisponible jusqu'à la reconnexion. Commandé par le
        # réseau local, il n'a besoin du compte que pour la carte et l'historique : il reste
        # utilisable, HA demande la reconnexion en même temps.
        t = replace_once(
            t,
            "        elif self._device.auth_failed:\n"
            "            ## Reload entry to trigger reauth and unload\n"
            "            self.hass.config_entries.async_schedule_reload(self._entry.entry_id)\n"
            "            return\n",
            "        elif self._device.auth_failed:\n"
            "            if self._device._protocol.prefer_cloud:\n"
            "                ## Reload entry to trigger reauth and unload\n"
            "                self.hass.config_entries.async_schedule_reload(self._entry.entry_id)\n"
            "                return\n"
            "            self._entry.async_start_reauth(self.hass)  # Once: ignored while it is in progress\n",
            "coordinator.py",
        )
        # Publicité de la Dreame Vacuum Card (non reprise) : bloc retiré, lien compris.
        t = regex_sub(
            t,
            r"\n            # Version check to ensure each user only sees dvc notification once\n"
            r"            if \(\n                frontend is not None\n.*?notification_id=f\"\{DOMAIN\}_dvc\",\n                \)\n",
            "\n",
            "coordinator.py",
        )
        return t

    edit(WORK / "coordinator.py", fn)
