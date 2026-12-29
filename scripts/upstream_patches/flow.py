"""Configuration amont (flow_base.py) : secrets masqués, reconnexion en attente gardée, liste des modèles lue
hors de la boucle."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .tools import WORK, edit, regex_sub, replace_once


def mask_secrets(t: str) -> str:
    """Mot de passe et jeton : champs masqués, jamais pré-remplis (le mot de passe enregistré
    n'est pas renvoyé au navigateur à la réauthentification)."""
    t = replace_once(
        t,
        "from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig\n",
        "from homeassistant.helpers.selector import (\n"
        "    SelectSelector,\n"
        "    SelectSelectorConfig,\n"
        "    TextSelector,\n"
        "    TextSelectorConfig,\n"
        "    TextSelectorType,\n"
        ")\n",
        "flow_base.py",
    )
    secret = "TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))"
    t = replace_once(
        t, "vol.Required(CONF_TOKEN, default=self.token): str,", f"vol.Required(CONF_TOKEN): {secret},", "flow_base.py"
    )
    # Trois formulaires de compte (réauthentification, Xiaomi, Dreame / Mova / Trouver).
    return regex_sub(
        t,
        re.escape("vol.Required(CONF_PASSWORD, default=self.password): str,"),
        f"vol.Required(CONF_PASSWORD): {secret},",
        "flow_base.py",
        3,
    )


def keep_pending_reauth(t: str) -> str:
    """« Ajouter une intégration » abandonnait aussi une reconnexion en attente (mot de passe
    changé) : le bandeau « Reconfigurer » disparaissait, même fenêtre refermée sans rien faire."""
    t = replace_once(
        t,
        "from homeassistant.config_entries import (\n",
        "from homeassistant.config_entries import (\n    SOURCE_USER,\n",
        "flow_base.py",
    )
    return replace_once(
        t,
        "self._async_in_progress(include_uninitialized=True)",
        'self._async_in_progress(include_uninitialized=True, match_context={"source": SOURCE_USER})',
        "flow_base.py",
    )


def reload_once(t: str) -> str:
    return reload_once_when_added_again(reload_once_after_reauth(t))


def reload_once_after_reauth(t: str) -> str:
    """Reconnexion alors que l'intégration tourne (robot commandé en local, compte refusé) : son
    écouteur la recharge dès que ses données changent. La recharger aussi d'ici le faisait deux
    fois, et Home Assistant le refuse à partir de 2026.12."""
    return regex_sub(
        t,
        r"                    return self\.async_update_reload_and_abort\(\n"
        r"                        self\._get_reauth_entry\(\),\n"
        r"                        data_updates=\{\n(?P<updates>.*?)                        \},\n"
        r"                    \)\n",
        "                    entry = self._get_reauth_entry()\n"
        "                    updates = {\n\\g<updates>                    }\n"
        "                    changed = {**entry.data, **updates} != dict(entry.data)\n"
        "                    result = self.async_update_and_abort(entry, data_updates=updates)\n"
        "                    ## A running entry is reloaded by its update listener\n"
        "                    if not (changed and entry.update_listeners):\n"
        "                        self.hass.config_entries.async_schedule_reload(entry.entry_id)\n"
        "                    return result\n",
        "flow_base.py",
    )


def reload_once_when_added_again(t: str) -> str:
    """Même raison, robot déjà configuré ajouté de nouveau (nouvelle adresse) : l'écouteur suffit."""
    return replace_once(
        t,
        "                    await self.async_set_unique_id(format_mac(self.mac))\n"
        "                    self._abort_if_unique_id_configured(\n"
        "                        updates={\n"
        "                            CONF_HOST: self.host,\n"
        "                            CONF_TOKEN: self.token,\n"
        "                            CONF_MAC: self.mac,\n"
        "                            CONF_DID: self.device_id,\n"
        "                        }\n"
        "                    )\n",
        "                    configured = await self.async_set_unique_id(format_mac(self.mac))\n"
        "                    self._abort_if_unique_id_configured(\n"
        "                        updates={\n"
        "                            CONF_HOST: self.host,\n"
        "                            CONF_TOKEN: self.token,\n"
        "                            CONF_MAC: self.mac,\n"
        "                            CONF_DID: self.device_id,\n"
        "                        },\n"
        "                        ## A running entry is reloaded by its update listener\n"
        "                        reload_on_update=not (configured and configured.update_listeners),\n"
        "                    )\n",
        "flow_base.py",
    )


def models_read_in_a_thread(t: str) -> str:
    """Liste des modèles (250 Ko à décompresser) : lue dans un fil. L'amont le faisait dans la boucle
    d'événements, HA arrêté le temps de la lecture."""
    where = "flow_base.py"
    t = regex_sub(
        t,
        r"(?m)^( +)self\.load_devices\(\)$",
        r"\1await self.hass.async_add_executor_job(self.load_devices)",
        where,
        3,
    )
    t = replace_once(t, "            self.models = {}\n", "            models = {}\n", where)
    return regex_sub(
        t,
        r"(?m)^                    self\.models\[\n(?P<key>.+\n)(?P<value> +\] = info\[1\]\n)",
        "                    models[\n\\g<key>\\g<value>            self.models = models\n",
        where,
    )


def write_flow_base(upstream_src: Path) -> None:
    """Le flux amont devient une base ; notre config_flow.py l'étend (import Tasshack)."""
    shutil.copy2(upstream_src / "config_flow.py", WORK / "flow_base.py")


def patch_flow_base() -> None:
    def fn(t: str) -> str:
        for change in (mask_secrets, keep_pending_reauth, reload_once, models_read_in_a_thread):
            t = change(t)
        return t

    edit(WORK / "flow_base.py", fn)
