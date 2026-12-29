"""Dates du robot : à l'heure réglée dans Home Assistant, avec leur fuseau et le décalage horaire de leur jour.

L'amont lisait l'heure du système. En conteneur sans variable TZ, c'est l'heure UTC : l'historique, les
sauvegardes de carte et « Ne pas déranger » étaient décalés. Il donnait aussi à une date passée le décalage
d'aujourd'hui (une date d'été, vue en hiver, avait une heure de trop), ou aucun fuseau : Home Assistant et le
navigateur la lisaient alors chacun à leur heure."""

from __future__ import annotations

from .tools import WORK, edit, replace_once

DT_UTIL = "from homeassistant.util import dt as dt_util\n"


def read_from_the_robot(t: str) -> str:
    where = "dreame/types.py"
    line = "from datetime import datetime\n"
    for old, new in (
        (
            line,
            f"{line}\n{DT_UTIL}\n\n"
            "def local_time(timestamp: float) -> datetime:\n"
            '    """Date in the time zone set in Home Assistant: its container may have another one."""\n'
            "    return dt_util.as_local(dt_util.utc_from_timestamp(timestamp))\n\n",
        ),
        ("                self.date = datetime.fromtimestamp(value)\n", "                self.date = local_time(value)\n"),
        ("            self.date = datetime.fromtimestamp(self.date)\n", "            self.date = local_time(self.date)\n"),
        (
            '                "date": time.strftime("%Y-%m-%d %H:%M", time.localtime(self.date.timestamp())),\n',
            '                "date": self.date.strftime("%Y-%m-%d %H:%M"),\n',
        ),
        (
            "            attributes_list[ATTR_UPDATED] = datetime.fromtimestamp(self.last_updated)\n",
            "            attributes_list[ATTR_UPDATED] = local_time(self.last_updated)\n",
        ),
    ):
        t = replace_once(t, old, new, where)
    return t


def shown_by_the_vacuum(t: str) -> str:
    where = "dreame/device.py"
    t = replace_once(t, "from typing import Any, Optional\n", f"from typing import Any, Optional\n\n{DT_UTIL}", where)
    t = replace_once(t, "from .types import (\n", "from .types import (\n    local_time,\n", where)
    for history, indent in (("cleaning_history", 28), ("cruising_history", 32)):
        t = replace_once(
            t,
            f"{history}[0].date.replace(\n{' ' * (indent + 4)}tzinfo=datetime.now().astimezone().tzinfo\n{' ' * indent})\n",
            f"{history}[0].date\n",
            where,
        )
        t = replace_once(
            t,
            f"                for history in self._{history}:\n"
            "                    date = time.strftime(\n"
            '                        "%Y-%m-%d %H:%M" if datetime.now().year != history.date.year else "%m-%d %H:%M",\n'
            "                        time.localtime(history.date.timestamp()),\n"
            "                    )\n",
            f"                for history in self._{history}:\n"
            "                    date = history.date.strftime(\n"
            '                        "%Y-%m-%d %H:%M" if dt_util.now().year != history.date.year else "%m-%d %H:%M"\n'
            "                    )\n",
            where,
        )
    t = replace_once(t, "                    now = datetime.now()\n", "                    now = dt_util.now()\n", where)
    t = replace_once(
        t,
        "{time.strftime('%x %X', time.localtime(item.date.timestamp()))}: Map",
        "{item.date.strftime('%x %X')}: Map",
        where,
    )
    # Cartes enregistrées : la seconde date, en millisecondes, était lue comme des secondes (erreur).
    return replace_once(
        t,
        "                        ATTR_DATE: (\n"
        "                            datetime.fromtimestamp(int(v.last_updated))\n"
        "                            if v.last_updated\n"
        "                            else datetime.fromtimestamp(v.timestamp_ms) if v.timestamp_ms else datetime.now()\n"
        "                        ),\n",
        "                        ATTR_DATE: local_time(\n"
        "                            int(v.last_updated or (v.timestamp_ms or 0) / 1000 or time.time())\n"
        "                        ),\n",
        where,
    )


def written_on_the_pictures(t: str) -> str:
    where = "dreame/map.py"
    t = replace_once(t, "from .types import (\n", "from .types import (\n    local_time,\n", where)
    return replace_once(
        t,
        "{time.strftime(('%Y.%m.%d %H:%M:%S' if bool(map_data.saved_map or map_data.recovery_map or map_data.wifi_map) "
        "else '%m/%d %H:%M'), time.localtime(map_data.last_updated))}",
        "{local_time(map_data.last_updated).strftime('%Y.%m.%d %H:%M:%S' if bool(map_data.saved_map or "
        "map_data.recovery_map or map_data.wifi_map) else '%m/%d %H:%M')}",
        where,
    )


def listed_by_the_camera(t: str) -> str:
    where = "camera.py"
    line = "from homeassistant.helpers import entity_platform, entity_registry\n"
    t = replace_once(t, line, line + DT_UTIL, where)
    t = replace_once(
        t,
        '{time.strftime("%m/%d/%y %H:%M" if datetime.now().year != history.date.year else "%m/%d %H:%M", '
        "time.localtime(history.date.timestamp()))}",
        '{history.date.strftime("%m/%d/%y %H:%M" if dt_util.now().year != history.date.year else "%m/%d %H:%M")}',
        where,
    )
    return replace_once(
        t, "{time.strftime('%x %X', time.localtime(map.date.timestamp()))}: Map", "{map.date.strftime('%x %X')}: Map", where
    )


def first_cleaning(t: str) -> str:
    where = "sensor.py"
    t = replace_once(
        t,
        "        value_fn=lambda value, entity: datetime.fromtimestamp(value).replace(\n"
        "            tzinfo=datetime.now().astimezone().tzinfo\n"
        "        ),\n",
        "        value_fn=lambda value, entity: dt_util.utc_from_timestamp(value),\n",
        where,
    )
    line = "from homeassistant.helpers.entity_platform import AddEntitiesCallback\n"
    return replace_once(t, line, line + DT_UTIL, where)


def patch_dates() -> None:
    edit(WORK / "dreame" / "types.py", read_from_the_robot)
    edit(WORK / "dreame" / "device.py", shown_by_the_vacuum)
    edit(WORK / "dreame" / "map.py", written_on_the_pictures)
    edit(WORK / "camera.py", listed_by_the_camera)
    edit(WORK / "sensor.py", first_cleaning)
