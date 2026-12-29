"""Dreame Vacuum Card (payante, non reprise) : tout ce qui ne servait qu'à elle est retiré.

L'amont charge le module de la carte s'il est présent, demande sa clé de licence, et lui sert les
données brutes des cartes avec ses jeux d'icônes par des adresses HTTP à part. Notre interface lit
la carte par WebSocket (control/map_stream.py) et les attributs des caméras ne donnent que des
images : rien d'autre ne s'en sert.

Passe en premier : les autres transformations travaillent sur le code déjà allégé.
"""

from __future__ import annotations

import re

from .tools import WORK, drop, edit, fail, regex_sub, replace_once


def patch_paid_card() -> None:
    edit(WORK / "const.py", lambda t: drop(t, "const.py", "CONF_DVC_KEY", "FRONTEND", "DVC"))
    edit(WORK / "__init__.py", card_module)
    edit(WORK / "coordinator.py", advert)
    edit(WORK / "flow_base.py", licence_key)
    edit(WORK / "camera.py", raw_map_views)
    edit(WORK / "dreame" / "map.py", icon_bundle)
    edit(WORK / "dreame" / "types.py", icon_bundle_type)
    edit(WORK / "diagnostics.py", without_bundle_argument)
    edit(WORK / "dreame" / "device.py", lambda t: drop(t, "dreame/device.py", "DreameVacuumDevice.obstacle_history_image"))


def card_module(t: str) -> str:
    """Module de la carte (« frontend.py ») : absent ici, donc ni chargement ni appels."""
    where = "__init__.py"
    t = replace_once(t, "from importlib import import_module\n", "", where)
    t = replace_once(
        t,
        "## Dynamically load frontend.py so that it can be easily stripped\n"
        "try:\n"
        '    frontend = import_module(f"{__package__}.frontend")\n'
        "except ModuleNotFoundError as ex:\n"
        '    if ex.name != f"{__package__}.frontend":\n'
        "        raise\n"
        "    frontend = None\n\n",
        "",
        where,
    )
    t = replace_once(
        t,
        "    if frontend is not None and hass.config_entries.async_entries(DOMAIN):\n"
        "        await frontend.setup(hass)\n",
        "",
        where,
    )
    return replace_once(t, "    if frontend is not None:\n        await frontend.remove(hass, entry)\n", "", where)


def advert(t: str) -> str:
    """Notification publicitaire de la carte, lien compris."""
    where = "coordinator.py"
    t = replace_once(t, "from . import frontend\n", "", where)
    t = replace_once(t, "    CONF_VERSION,\n    CONF_DVC_KEY,\n", "    CONF_VERSION,\n", where)
    return regex_sub(
        t,
        r"\n            # Version check to ensure each user only sees dvc notification once\n"
        r"            if \(\n                frontend is not None\n.*?notification_id=f\"\{DOMAIN\}_dvc\",\n                \)\n",
        "\n",
        where,
    )


def licence_key(t: str) -> str:
    """Clé de licence : ni champ dans les réglages, ni dernière étape de l'ajout (qui créait
    l'entrée : elle l'est maintenant dès les réglages choisis)."""
    where = "flow_base.py"
    t = replace_once(t, "from . import frontend\n", "", where)
    t = replace_once(t, "    CONF_VERSION,\n    CONF_DVC_KEY,\n", "    CONF_VERSION,\n", where)
    # Réglages d'un robot déjà ajouté. La clé était leur seule erreur possible.
    t = replace_once(
        t,
        "        errors = {}\n"
        "        dvc = frontend is not None or bool(self._config_entry.options.get(CONF_DVC_KEY))\n",
        "",
        where,
    )
    t = regex_sub(t, r"            if dvc:\n                key = .*?errors\[\"base\"\] = \"invalid_key\"\n\n", "", where)
    t = replace_once(
        t,
        "            if not errors:\n"
        '                return self.async_create_entry(title="", data={**self._config_entry.options, **user_input})\n',
        '            return self.async_create_entry(title="", data={**self._config_entry.options, **user_input})\n',
        where,
    )
    t = regex_sub(t, r"        if dvc:\n            data_schema = data_schema\.extend\(\n.*?\n            \)\n", "", where)
    t = replace_once(
        t,
        '            step_id="init",\n            data_schema=data_schema,\n            errors=errors,\n',
        '            step_id="init",\n            data_schema=data_schema,\n',
        where,
    )
    # Ajout d'un robot.
    created = re.search(
        r"            return self\.async_create_entry\(\n                title=self\.name,\n.*?\n            \)\n", t, re.S
    )
    if created is None:
        fail(f"création de l'entrée introuvable dans {where}")
    t = replace_once(
        t,
        "                CONF_PREFER_CLOUD: self.prefer_cloud,\n"
        "            }\n\n"
        "            if frontend is None:\n"
        "                return await self.async_step_dvc({})\n"
        "            return await self.async_step_dvc()\n",
        "                CONF_PREFER_CLOUD: self.prefer_cloud,\n"
        "                CONF_VERSION: VERSION,\n"
        "            }\n\n" + created.group(0),
        where,
    )
    return drop(t, where, "DreameVacuumFlowHandler.async_step_dvc")


def raw_map_views(t: str) -> str:
    """Vues HTTP des caméras : seulement celles que les attributs des caméras donnent, et seulement
    des images (ou le fichier d'une sauvegarde), plus les données brutes ni les jeux d'icônes."""
    where = "camera.py"
    for view in ("CameraDataView", "CameraObstacleHistoryView", "CameraResourcesView"):
        t = replace_once(t, f"        hass.http.register_view({view}(camera))\n", "", where)
        t = drop(t, where, view)
    entity = "DreameVacuumCameraEntity"
    unused = ("_map_data_json", "map_data_string", "saved_map_data_string", "recovery_map_data_string", "resources")
    t = drop(t, where, *(f"{entity}.{name}" for name in (*unused, "obstacle_history_image")))
    # Vues gardées : paramètres « data » et « resources ».
    flag = r'\((?P<n>data|resources) == True or (?P=n) == "true" or (?P=n) == "1"\)'
    t = regex_sub(t, rf' +data = request\.query\.get\("data"\)\n +data = data and {flag}\n', "", where, 3)
    t = regex_sub(t, r' +resources = request\.query\.get\("resources"\)\n', "", where, 3)
    t = regex_sub(t, rf" +data,\n(?P<between>(?: +(?:cleaning|wifi) and [^\n]*\n)*) +data and resources and {flag},\n", r"\g<between>", where, 3)
    t = replace_once(t, "        data = False\n", "", where)
    t = replace_once(t, "camera.wifi_map_data(\n        )", "camera.wifi_map_data()", where)
    t = regex_sub(t, r'gzip\.compress\(bytes\(result, "utf-8"\)\) if data(?: and not file)? else result', "result", where, 3)
    t = regex_sub(t, r"JSON_CONTENT_TYPE if data else PNG_CONTENT_TYPE", "PNG_CONTENT_TYPE", where, 3)
    t = regex_sub(t, r' +if data:\n +response\.headers\["Content-Encoding"\] = "gzip"\n', "", where, 2)
    t = regex_sub(
        t,
        r' +elif data:\n +response\.headers\["Content-Encoding"\] = "gzip"\n +response\.headers\["Cache-Control"\] = [^\n]*\n',
        "",
        where,
    )
    for unused_import in ("import gzip\n", "from homeassistant.components.http import HomeAssistantView\n"):
        t = replace_once(t, unused_import, "", where)
    return images_only(t, where)


def images_only(t: str, where: str) -> str:
    """Méthodes appelées par ces vues : l'image, sans la branche des données brutes."""
    t = replace_once(
        t,
        "    async def history_map_image(self, index, info_text, cruising, data, cleaning_map, wifi_map, include_resources):\n",
        "    async def history_map_image(self, index, info_text, cruising, cleaning_map, wifi_map):\n",
        where,
    )
    t = regex_sub(
        t,
        r"\n                if data:\n                    return await self\.hass\.async_add_executor_job\(\n"
        r"                        DreameVacuumMapRenderer\.get_data,\n.*?\n                    \)\n",
        "\n",
        where,
    )
    t = replace_once(
        t,
        "    async def recovery_map(self, index, info_text, data, include_resources):\n",
        "    async def recovery_map(self, index, info_text):\n",
        where,
    )
    t = replace_once(
        t,
        "                if data:\n"
        "                    return await self.hass.async_add_executor_job(self._map_data_json, map_data, include_resources)\n"
        "                else:\n"
        "                    map_data = await self._try_call(self.device.get_map_for_render, map_data)\n"
        '                    return await self._get_proxy_image(index, map_data, info_text, "recovery")\n',
        "                map_data = await self._try_call(self.device.get_map_for_render, map_data)\n"
        '                return await self._get_proxy_image(index, map_data, info_text, "recovery")\n',
        where,
    )
    t = replace_once(
        t,
        "    async def wifi_map_data(self, data, include_resources):\n",
        "    async def wifi_map_data(self):\n",
        where,
    )
    return replace_once(
        t,
        "                    if data:\n"
        "                        return await self.hass.async_add_executor_job(self._map_data_json, map_data, include_resources)\n"
        "                    else:\n"
        "                        map_data = await self._try_call(self.device.get_map_for_render, map_data)\n"
        "                        return await self._get_proxy_image(\n"
        "                            map_data.map_index if self.map_index == 0 else self.map_index,\n"
        "                            map_data,\n"
        "                            False,\n"
        '                            "wifi",\n'
        "                            1,\n"
        "                        )\n",
        "                    map_data = await self._try_call(self.device.get_map_for_render, map_data)\n"
        "                    return await self._get_proxy_image(\n"
        "                        map_data.map_index if self.map_index == 0 else self.map_index,\n"
        "                        map_data,\n"
        "                        False,\n"
        '                        "wifi",\n'
        "                        1,\n"
        "                    )\n",
        where,
    )


def icon_bundle(t: str) -> str:
    """Icônes jointes aux données de la carte : notre interface a les siennes."""
    where = "dreame/map.py"
    for unused_import in ("MapRendererResources", "SEGMENT_TYPE_CODE_TO_NAME"):
        t = replace_once(t, f"    {unused_import},\n", "", where)
    t = drop(t, where, "DreameVacuumMapRenderer.MAP_FONT_UNPACKED", "DreameVacuumMapRenderer.get_resources")
    t = replace_once(t, "        include_resources: bool = False,\n", "", where)
    t = replace_once(
        t,
        "        resources = DreameVacuumMapRenderer.get_resources(capability, icon_set) if include_resources else None\n\n",
        "",
        where,
    )
    t = regex_sub(t, r"                resources=resources,\n", "", where, 2)
    return without_bundle_argument(t, where, 2)


def without_bundle_argument(t: str, where: str = "diagnostics.py", count: int = 1) -> str:
    """Appels de `get_data` : le 4e argument (joindre les icônes) n'existe plus."""
    return regex_sub(
        t,
        r"(DreameVacuumMapRenderer\.get_data\(\s*[\w.]+, [\w.]+, (?:icon_set|0)), False(?=[,)])",
        r"\1",
        where,
        count,
    )


def icon_bundle_type(t: str) -> str:
    where = "dreame/types.py"
    t = drop(t, where, "MapRendererResources")
    return replace_once(t, "    resources: MapRendererResources = None\n", "", where)
