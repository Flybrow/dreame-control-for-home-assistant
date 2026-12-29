"""Commande que le robot refuse, ou à laquelle il ne répond pas : une erreur, jamais un succès.

L'amont la notait dans le journal et rendait la main comme si elle était faite : Home Assistant
l'annonçait réussie à l'utilisateur, ou à son automatisation. Le pilote lève maintenant une erreur, après
avoir remis l'ancienne valeur ; ses envois sans attente rendent la réponse à venir (`answering`)."""

from __future__ import annotations

from .tools import WORK, edit, fail, regex_sub, replace_once

DEVICE = "dreame/device.py"
FAILED = 'raise DeviceException(key="property_not_updated", parameter=prop.name, value=ex) from None\n'


def patch_refusals() -> None:
    edit(WORK / "dreame" / "protocol.py", lambda t: local_robot(answers(t)))
    edit(WORK / "dreame" / "map.py", lambda t: known_direction(map_request(t)))

    def fn(t: str) -> str:
        for change in (settings, own_orders, map_changes, walls, restoration, shortcuts, actions, self_repair, one_drying_at_a_time):
            t = change(t)
        return t

    edit(WORK / "dreame" / "device.py", fn)
    for file in ("button.py", "vacuum.py"):  # Boutons du robot, remise à zéro d'un consommable
        edit(WORK / file, lambda t, file=file: replace_once(t, "self.device.call_action,\n", "self.device.run_action,\n", file))
    edit(WORK / "coordinator.py", dismissed_warning)


def answers(t: str) -> str:
    """Ce que vaut la réponse du robot à une commande."""
    where = "dreame/protocol.py"
    t = replace_once(t, "from threading import Thread, Lock\n", "from concurrent.futures import Future\nfrom threading import Thread, Lock\n", where)
    t = replace_once(
        t, "from .exceptions import DeviceException\n", "from .exceptions import CommandFailedException, DeviceException\n", where
    )
    return replace_once(
        t,
        "\n\ndef _run_callback(callback, response) -> None:\n",
        "\n\n"
        "def refusal(response) -> str | None:\n"
        '    """Why the robot did not do what it was asked: no answer, or another code than 0. None when it did."""\n'
        "    answer = response[0] if isinstance(response, list) and response else response\n"
        "    if not answer:\n"
        '        return "no answer"\n'
        '    return None if answer.get("code") == 0 else f"code {answer.get(\'code\')}"\n'
        "\n\n"
        "def refusals(response, count: int) -> list[str | None]:\n"
        '    """The same for each of the properties sent together: they have an answer each, or one for all."""\n'
        "    answers = response if isinstance(response, list) and len(response) == count else [response] * count\n"
        "    return [refusal(answer) for answer in answers]\n"
        "\n\n"
        "def accepted(response):\n"
        '    """The answer of the robot to a command that it did; an error otherwise."""\n'
        "    if refusal(response):\n"
        "        raise CommandFailedException()\n"
        "    return response\n"
        "\n\n"
        "def answering(callback=None):\n"
        '    """For a command sent without waiting: its answer to come, and what the sending calls with it."""\n'
        "    answer = Future()\n"
        "    answer.set_running_or_notify_cancel()  ## Whoever stops waiting does not cancel the command\n"
        "\n"
        "    def answered(response) -> None:\n"
        "        try:\n"
        "            if callback:\n"
        "                callback(response)\n"
        "            answer.set_result(accepted(response))\n"
        "        except Exception as ex:\n"
        "            answer.set_exception(ex)\n"
        "            raise\n"
        "\n"
        "    return answer, answered\n"
        "\n\ndef _run_callback(callback, response) -> None:\n",
        where,
    )


def local_robot(t: str) -> str:
    """Robot commandé sur le réseau local : les erreurs de python-miio passaient telles quelles, et Home Assistant ne
    disait que « erreur inconnue »."""
    where = "dreame/protocol.py"
    t = replace_once(
        t,
        "from miio.miioprotocol import MiIOProtocol\n",
        "from miio.exceptions import DeviceError, DeviceException as MiioException\nfrom miio.miioprotocol import MiIOProtocol\n",
        where,
    )
    sent = "return self.device.send(method, parameters=parameters, retry_count=retry_count)\n"
    return replace_once(
        t,
        f"        if self.device:\n            {sent}",
        "        if self.device:\n"
        "            try:\n"
        f"                {sent}"
        "            except DeviceError as ex:  ## The robot answered that it did not do it\n"
        "                raise CommandFailedException(str(ex)) from ex\n"
        "            except MiioException as ex:\n"
        '                raise DeviceException(str(ex) or "no answer", key="device_unavailable") from ex\n',
        where,
    )


def several_at_once(t: str) -> str:
    """Réglages envoyés ensemble : le robot répond à chacun. L'amont ne lisait que la première réponse, souvent
    celle d'un réglage qui accompagne celui demandé. Ceux acceptés restent ; ceux refusés reprennent leur valeur.
    Un réglage que ce robot n'a jamais donné peut manquer à son modèle : son refus n'est pas un échec, il est
    seulement dit au journal."""
    t = replace_once(
        t,
        "        dirty_entries = {}\n        for prop, value in properties.items():\n",
        "        dirty_entries = {}\n        never_read = set()\n        for prop, value in properties.items():\n",
        DEVICE,
    )
    t = replace_once(
        t,
        "                    if current_value[prop] is None:\n                        current_value[prop] = value\n",
        "                    if current_value[prop] is None:\n"
        "                        never_read.add(prop)\n"
        "                        current_value[prop] = value\n",
        DEVICE,
    )
    return cut(
        t,
        "                result = self._protocol.set_properties(values)\n",
        '                raise DeviceException(key="property_not_updated", parameter=properties, value=ex) from None\n',
        "                answers = refusals(self._protocol.set_properties(values), len(values))\n"
        "            except Exception as ex:\n"
        "                answers = [ex] * len(values)\n"
        "\n"
        "            refused = {prop: why for prop, why in zip(changed_props, answers) if why}\n"
        "            if len(refused) < len(values):\n"
        "                for prop in never_read & refused.keys():\n"
        '                    _LOGGER.warning("Property %s not updated: %s", prop.name, refused.pop(prop))\n'
        "            for prop in changed_props:\n"
        "                dirty = dirty_entries.get(prop)\n"
        "                ours = dirty is not None and self._dirty_data.get(prop.value) is dirty\n"
        "                if prop not in refused:\n"
        '                    _LOGGER.info("Update Property: %s: %s -> %s", prop.name, current_value[prop], properties[prop])\n'
        "                    if ours:\n"
        "                        dirty.update_time = time.time()\n"
        "                elif ours or dirty is None:\n"
        "                    self._update_property(prop, current_value[prop])\n"
        "                    if ours:\n"
        "                        prev_dirty = previous_dirty.get(prop)\n"
        "                        if prev_dirty is not None:\n"
        "                            prev_dirty.previous_value = dirty.previous_value\n"
        "                            self._dirty_data[prop.value] = prev_dirty\n"
        "                        else:\n"
        "                            del self._dirty_data[prop.value]\n"
        "\n"
        "            if refused:\n"
        "                self.schedule_update(1)\n"
        "                prop, why = next(iter(refused.items()))\n"
        '                raise DeviceException(key="property_not_updated", parameter=prop.name, value=why)\n'
        "            self.schedule_update(3)\n"
        "            return True\n",
    )


def settings(t: str) -> str:
    """Réglages : un seul chemin d'échec, celui des erreurs, qui remet l'ancienne valeur puis le dit. L'amont
    en avait un second, muet, pour les refus ; ses réglages automatiques et IA taisaient les deux."""
    t = replace_once(
        t,
        "from .protocol import DreameVacuumProtocol\n",
        "from .protocol import DreameVacuumProtocol, accepted, answering, refusal, refusals\n",
        DEVICE,
    )
    refused = "if refused := refusal(result):\n{0}    raise DeviceException(refused)\n"
    # Une propriété.
    t = cut(
        t,
        "                if result is None or result[0][\"code\"] != 0:\n"
        "                    if prop != DreameVacuumProperty.KEEP_ALIVE:\n",
        "                    self.schedule_update(2)\n"
        "                    return False\n"
        "                else:\n"
        '                    _LOGGER.info("Update Property: %s: %s -> %s", prop.name, current_value, value)\n'
        "                    if dirty is not None and self._dirty_data.get(prop.value) is dirty:\n"
        "                        dirty.update_time = time.time()\n"
        "\n"
        "                    self.schedule_update(3)\n"
        "                    return True\n",
        "                " + refused.format(" " * 16) + '                _LOGGER.info("Update Property: %s: %s -> %s", prop.name, current_value, value)\n'
        "                if dirty is not None and self._dirty_data.get(prop.value) is dirty:\n"
        "                    dirty.update_time = time.time()\n"
        "\n"
        "                self.schedule_update(3)\n"
        "                return True\n",
    )
    t = replace_once(
        t,
        "            except Exception as ex:\n"
        "                if dirty is None or self._dirty_data.get(prop.value) is dirty:\n"
        "                    self._update_property(prop, current_value)\n",
        "            except Exception as ex:\n"
        "                if dirty is None or self._dirty_data.get(prop.value) is dirty:\n"
        "                    if prop != DreameVacuumProperty.KEEP_ALIVE:  ## Its return to 0 would send it again\n"
        "                        self._update_property(prop, current_value)\n",
        DEVICE,
    )
    t = several_at_once(t)
    # Réglages IA (`set_ai_detection`, plus bas, dit le refus).
    t = cut(
        t,
        '                if result is None or result[0]["code"] != 0:\n'
        "                    _LOGGER.error(\n"
        '                        "AI Property not updated: %s: %s -> %s",\n',
        "                else:\n"
        "                    if self._dirty_ai_data.get(prop.name) is dirty:\n"
        "                        dirty.update_time = time.time()\n",
        "                if self._dirty_ai_data.get(prop.name) is dirty:\n"
        "                    dirty.update_time = time.time()\n",
    )
    t = replace_once(
        t,
        "                    self.ai_data[prop.name] = current_value\n"
        "                    self._property_changed(False)\n"
        "            return result\n",
        "                    self.ai_data[prop.name] = current_value\n"
        "                    self._property_changed(False)\n"
        f"                {FAILED}"
        "            return result\n",
        DEVICE,
    )
    # Réglage que le robot n'a pas : il était nommé « ai_property ».
    t = regex_sub(t, r'NotSupportedException\(feature="ai_property"\)', "NotSupportedException(feature=prop.name.lower())", DEVICE, 2, exact=True)
    # Réglages automatiques : toujours jusqu'à la réponse. Ceux que l'amont envoyait sans l'attendre
    # accompagnent un autre envoi (aspiration, lavage), qui ne part qu'ensuite.
    t = cut(
        t,
        "                    if sync:\n"
        "                        result = self._protocol.set_property(\n",
        "                    else:\n"
        '                        _LOGGER.info("Update Property: %s: %s -> %s", prop.name, current_value, value)\n'
        "                        if self._dirty_auto_switch_data.get(prop.name) is dirty:\n"
        "                            dirty.update_time = time.time()\n"
        "                except:\n",
        '                    result = self._protocol.set_property(mapping["siid"], mapping["piid"], new_value, 1)\n'
        "                    " + refused.format(" " * 20)
        + '                    _LOGGER.info("Update Property: %s: %s -> %s", prop.name, current_value, value)\n'
        "                    if self._dirty_auto_switch_data.get(prop.name) is dirty:\n"
        "                        dirty.update_time = time.time()\n"
        "                except Exception as ex:\n",
    )
    t = replace_once(
        t,
        "                        self.auto_switch_data[prop.name] = current_value\n"
        "                        self._property_changed(False)\n"
        "                return result\n",
        "                        self.auto_switch_data[prop.name] = current_value\n"
        "                        self._property_changed(False)\n"
        f"                    {FAILED}"
        "                return result\n",
        DEVICE,
    )
    t = replace_once(
        t,
        "    def set_auto_switch_property(\n"
        "        self, prop: DreameVacuumAutoSwitchProperty, value: int, sync=True\n"
        "    ) -> dict[str, Any] | None:\n",
        "    def set_auto_switch_property(self, prop: DreameVacuumAutoSwitchProperty, value: int) -> dict[str, Any] | None:\n",
        DEVICE,
    )
    t = regex_sub(t, r"(self\.set_auto_switch_property\((?:[^()]|\([^()]*\))*?),\s*False,?(\s*\))", r"\1\2", DEVICE, 13, exact=True)
    # Ceux qui n'ont pas de valeur à remettre.
    for name, retries in (("settings", 3), ("payload", 1), ("payload", 3)):
        sent = f'return self._protocol.set_property(mapping["siid"], mapping["piid"], {name}, {retries})\n'
        t = replace_once(t, sent, f"return accepted({sent[7:-1]})\n", DEVICE)
    return replace_once(
        t,
        "            return self._protocol.set_property(\n"
        '                mapping["siid"],\n'
        '                mapping["piid"],\n'
        '                str(json.dumps(settings, separators=(",", ":"))).replace(" ", ""),\n'
        "                3,\n"
        "            )\n",
        '            settings = str(json.dumps(settings, separators=(",", ":"))).replace(" ", "")\n'
        '            return accepted(self._protocol.set_property(mapping["siid"], mapping["piid"], settings, 3))\n',
        DEVICE,
    )


def own_orders(t: str) -> str:
    """Envois que personne n'a demandés (fin de nettoyage, préparation d'une zone, évacuation finie) : un
    refus est noté, ce qui suit continue."""
    t = replace_once(
        t,
        "    def set_property(\n        self,\n",
        "    def _quietly(self, command, *args) -> None:\n"
        '        """Order that nobody asked for: the robot may refuse it, what follows goes on."""\n'
        "        try:\n"
        "            command(*args)\n"
        "        except DeviceException as ex:\n"
        '            _LOGGER.warning("%s", ex)\n'
        "\n"
        "    def set_property(\n        self,\n",
        DEVICE,
    )
    t = regex_sub(
        t,
        r"self\.set_auto_switch_property\((\s*)(DreameVacuumAutoSwitchProperty\.(?:CLEANGENIUS|CLEANING_ROUTE),)",
        r"self._quietly(\1self.set_auto_switch_property, \2",
        DEVICE,
        8,
        exact=True,
    )
    t = regex_sub(
        t,
        r"(\n +)self\.set_property\((DreameVacuumProperty\.DRAINAGE_STATUS, 0\)\n)",
        r"\1self._quietly(self.set_property, \2",
        DEVICE,
        2,
        exact=True,
    )
    for level, value in (
        ("_update_suction_level", "suction_level[0] if isinstance(suction_level, list) else suction_level"),
        ("_update_water_level", "int(water_volume[0] if isinstance(water_volume, list) else water_volume)"),
    ):
        sent = f"            self.{level}({value})\n"
        if t.count(sent) != 2:  # Zone et point
            fail(f"motif attendu deux fois dans {DEVICE} : {sent.strip()}")
        t = t.replace(sent, f"            self._quietly(self.{level}, {value})\n")
    return t


def map_changes(t: str) -> str:
    """Changements de carte : la réponse à venir pour les envois sans attente, une erreur pour les autres."""
    t = replace_once(
        t,
        "        self._protocol.action_async(callback, mapping[\"siid\"], mapping[\"aiid\"], parameters)\n",
        "        answer, answered = answering(callback)\n"
        "        self._protocol.action_async(answered, mapping[\"siid\"], mapping[\"aiid\"], parameters)\n"
        "        return answer\n",
        DEVICE,
    )
    t = replace_once(
        t,
        "    def update_map_data_async(self, parameters: dict[str, Any] | list[dict[str, Any]], cb=None):\n"
        '        """Send update map action to the device."""\n',
        "    def update_map_data_async(self, parameters: dict[str, Any] | list[dict[str, Any]], cb=None) -> Future:\n"
        '        """Send update map action to the device, without waiting: its answer to come."""\n',
        DEVICE,
    )
    t = replace_once(t, "from datetime import datetime\n", "from concurrent.futures import Future\nfrom datetime import datetime\n", DEVICE)
    # Fin d'une commande : la réponse n'était pas rendue.
    t = regex_sub(t, r"(\n +)self\.update_map_data_async\(", r"\1return self.update_map_data_async(", DEVICE, 5, exact=True)
    t = replace_once(
        t,
        "                self._map_manager.request_next_map_list()\n"
        "                self._last_map_list_request = 0\n"
        "\n"
        "        return response\n",
        "                self._map_manager.request_next_map_list()\n"
        "                self._last_map_list_request = 0\n"
        "\n"
        "        return accepted(response)\n",
        DEVICE,
    )
    # Étage à choisir d'abord : le refus arrête la commande.
    t = replace_once(
        t,
        '        return self._change_map({"sm": {}, "mapid": map_id}, "set_selected_map", map_id)\n',
        "        try:\n"
        '            return self._change_map({"sm": {}, "mapid": map_id}, "set_selected_map", map_id)\n'
        "        except CommandFailedException:\n"
        "            raise MapSelectFailedException() from None\n",
        DEVICE,
    )
    t = regex_sub(
        t,
        r"if not (self\.set_selected_map\(map_id\)):\n +raise MapSelectFailedException\(\)\n",
        r"\1\n",
        DEVICE,
        9,
        exact=True,
    )
    return replace_once(
        t,
        "            return self._map_manager.request_new_map()\n",
        "            self._map_manager.request_new_map()\n"
        "            if self._map_manager.map_request_refused:\n"
        "                raise CommandFailedException()\n"
        "            return\n",
        DEVICE,
    )


def walls(t: str) -> str:
    """Murs et portes : le pilote ne sait que déplacer ceux de la carte. Un autre nombre était ignoré, et l'action
    réussissait. Une liste vide ne change rien."""
    before, start, after = t.partition("    def set_walls(self, walls, doors, map_id=None)")
    body, end, after = after.partition("\n    def ")
    body = replace_once(
        body,
        "            if map_id != self._map_manager.selected_map.map_id:\n",
        "            known = map_data_list[map_id]\n"
        "            for room, given in walls.items():\n"
        "                expected = len((known.walls or {}).get(int(room), []))\n"
        "                if given and len(given) != expected:\n"
        '                    value = f"{room}: {len(given)}/{expected}"\n'
        '                    raise InvalidActionException(key="invalid_value", parameter="walls", value=value)\n'
        "            if doors and len(doors) != len(known.doors or []):\n"
        '                value = f"{len(doors)}/{len(known.doors or [])}"\n'
        '                raise InvalidActionException(key="invalid_value", parameter="doors", value=value)\n'
        "\n"
        "            if map_id != self._map_manager.selected_map.map_id:\n",
        f"{DEVICE} (set_walls)",
    )
    return before + start + body + end + after


def known_direction(t: str) -> str:
    """Mur donné sans son type ou sa direction (la carte exportée ne les a pas toujours) : il garde les siens."""
    where = "dreame/map.py"
    t = replace_once(
        t,
        "                            for wall in walls[id]:\n",
        "                            for wall, known in zip(walls[id], map_data.walls[segment_id]):\n",
        where,
    )
    line = "                                        {},\n"
    given = kept = line.format("wall[8]") + line.format("None") + line.format("wall[9]") + line.format("wall[10]")
    for value, field in (("wall[8]", "type"), ("wall[9]", "x"), ("wall[10]", "y")):
        kept = kept.replace(value, f"known.{field} if {value} is None else {value}")
    return replace_once(t, given, kept, where)


def restoration(t: str) -> str:
    """Carte restaurée : une seule suite pour tous les échecs (choix de l'étage, envoi, refus), qui remet l'état
    d'avant. L'amont ne le faisait que pour un refus : sans réponse, la restauration restait « en cours » et la
    suivante était refusée. Il remettait aussi la carte d'avant, donc celle d'un autre étage quand le robot venait
    d'en changer. Acceptée par un robot sans compte, donc sans gestionnaire de cartes, elle finissait en erreur."""
    return cut(
        t,
        "        current_map = copy.deepcopy(self.status.current_map)\n"
        "        if self._map_manager and map_id != self._map_manager.selected_map.map_id and self.capability.lidar_navigation:\n",
        "        self._map_manager.schedule_update(5)\n        self.schedule_update(1)\n        return response\n",
        "        try:\n"
        "            if (\n"
        "                self._map_manager\n"
        "                and map_id != self._map_manager.selected_map.map_id\n"
        "                and self.capability.lidar_navigation\n"
        "            ):\n"
        "                self.set_selected_map(map_id)\n"
        "\n"
        "            mapping = self.property_mapping[DreameVacuumProperty.MAP_RECOVERY]\n"
        "            response = self._protocol.set_property(\n"
        '                mapping["siid"],\n'
        '                mapping["piid"],\n'
        '                str(json.dumps({"map_id": map_id, "map_url": map_url}, separators=(",", ":"))).replace(" ", ""),\n'
        "            )\n"
        "            if refused := refusal(response):\n"
        "                raise DeviceException(refused)\n"
        "        except Exception as ex:\n"
        '            _LOGGER.error("Map recovery failed: %s", ex)\n'
        "            self._update_property(DreameVacuumProperty.MAP_RECOVERY_STATUS, map_recovery_status, False)\n"
        '            raise CommandFailedException(key="map_recovery_failed", error=ex) from None\n'
        "        if self._map_manager:\n"
        "            self._map_manager.schedule_update(5)\n"
        "        self.schedule_update(1)\n"
        "        return response\n",
    )


def map_request(t: str) -> str:
    """Demande de carte : la commande « Demander la carte » doit savoir si le robot l'a refusée."""
    where = "dreame/map.py"
    t = replace_once(t, "from .protocol import DreameVacuumProtocol\n", "from .protocol import DreameVacuumProtocol, refusal\n", where)
    t = replace_once(
        t,
        '            return self._protocol.action(mapping["siid"], mapping["aiid"], payload, 0)\n'
        "        except Exception as ex:\n"
        '            _LOGGER.warning("Send request map failed: %s", ex)\n'
        "        return None\n",
        '            response = self._protocol.action(mapping["siid"], mapping["aiid"], payload, 0)\n'
        "        except Exception as ex:\n"
        '            _LOGGER.warning("Send request map failed: %s", ex)\n'
        "            response = None\n"
        "        self.map_request_refused = bool(refusal(response))\n"
        "        return response\n",
        where,
    )
    return replace_once(
        t,
        "        self._new_map_request_time: int = None\n",
        "        self._new_map_request_time: int = None\n"
        "        self.map_request_refused = False  # Last answer of the robot to a map request\n",
        where,
    )


def shortcuts(t: str) -> str:
    """Relecture des raccourcis : la réponse à venir, comme les changements de carte. Nouveau nom refusé : l'amont
    remettait le raccourci lui-même à la place de son ancien nom, et plus aucune entité n'était à jour."""
    t = replace_once(
        t,
        "            current_name = self.status.shortcuts[shortcut_id]\n",
        "            current_name = self.status.shortcuts[shortcut_id].name\n",
        DEVICE,
    )
    t = replace_once(
        t,
        "        mapping = self.action_mapping[DreameVacuumAction.SHORTCUTS]\n"
        "        return self._protocol.action_async(\n"
        "            callback,\n",
        "        mapping = self.action_mapping[DreameVacuumAction.SHORTCUTS]\n"
        "        answer, answered = answering(callback)\n"
        "        self._protocol.action_async(\n"
        "            answered,\n",
        DEVICE,
    )
    t = replace_once(
        t,
        "            ],\n        )\n\n    def call_action(self, action: DreameVacuumAction,",
        "            ],\n        )\n        return answer\n\n    def call_action(self, action: DreameVacuumAction,",
        DEVICE,
    )
    return replace_once(
        t,
        '                            self.call_shortcut_action_async(callback, "GET_COMMANDS")\n',
        '                            return self.call_shortcut_action_async(callback, "GET_COMMANDS")\n',
        DEVICE,
    )


def actions(t: str) -> str:
    """Actions dont personne ne lisait la réponse."""
    t = replace_once(
        t,
        "    def call_action(self, action: DreameVacuumAction,",
        "    def run_action(self, action: DreameVacuumAction, parameters: dict[str, Any] = None) -> dict[str, Any]:\n"
        '        """Call an action that has nothing to put back when the robot does not do it."""\n'
        "        return accepted(self.call_action(action, parameters))\n"
        "\n"
        "    def call_action(self, action: DreameVacuumAction,",
        DEVICE,
    )
    # Demande de carte d'un robot sans compte (donc sans gestionnaire de cartes).
    asked = "        return self.{}(\n            DreameVacuumAction.REQUEST_MAP,\n"
    t = replace_once(t, asked.format("call_action"), asked.format("run_action"), DEVICE)
    # Alerte à effacer, éclairage de la caméra : ancienne valeur déjà remise.
    for restored in (
        "                    self._update_property(DreameVacuumProperty.ERROR, current_error, False)\n",
        "                self._update_property(DreameVacuumProperty.CAMERA_LIGHT_BRIGHTNESS, str(current_value))\n",
    ):
        indent = " " * (len(restored) - len(restored.lstrip()))
        t = replace_once(t, restored, f"{restored}{indent}raise CommandFailedException()\n", DEVICE)
    # Base de lavage : ses commandes lisent la réponse elles-mêmes, pour remettre l'état d'avant.
    own = "    def start_self_wash_base(self, parameters: dict[str, Any] = None) -> dict[str, Any] | None:\n"
    t = regex_sub(t, r"(= )self\.start_self_wash_base\(", r"\1self._self_wash_base(", DEVICE, 11, exact=True)
    t = replace_once(
        t,
        f'{own}        """Start self-wash base for cleaning or drying the mop."""\n',
        f'{own}        """Start self-wash base for cleaning or drying the mop."""\n'
        "        return accepted(self._self_wash_base(parameters))\n"
        "\n"
        f"{own.replace('start_self', '_self')}",
        DEVICE,
    )
    # Commande brute : le robot répond un code par élément, ou autre chose qu'un code.
    return replace_once(
        t,
        '            _LOGGER.info("Send command response: %s", response)\n'
        "        self.schedule_update(2, True)\n",
        '            _LOGGER.info("Send command response: %s", response)\n'
        "        self.schedule_update(2, True)\n"
        "        answers = response if isinstance(response, list) else [response]\n"
        '        codes = [answer["code"] for answer in answers if isinstance(answer, dict) and "code" in answer]\n'
        "        if response is None or (codes and 0 not in codes):\n"
        "            raise CommandFailedException()\n",
        DEVICE,
    )


def self_repair(t: str) -> str:
    """Auto-réparation de la base sans réponse du robot : elle restait affichée en cours."""
    sent = 'self._protocol.set_property(mapping["siid"], mapping["piid"], \'{"bittest":[17,0]}\')'
    return cut(
        t,
        f"            result = {sent}\n",
        '                raise InvalidActionException(key="start_failed", operation="self_repairing")\n            return result\n',
        "            try:\n"
        f"                return accepted({sent})\n"
        "            except Exception as ex:\n"
        '                _LOGGER.error("Start self repairing failed: %s", ex)\n'
        "                self._update_property(DreameVacuumProperty.STATUS, current)\n"
        '                raise InvalidActionException(key="start_failed", operation="self_repairing") from None\n'
        "            finally:\n"
        "                self.schedule_update(3)\n",
    )


def one_drying_at_a_time(t: str) -> str:
    """Séchage de la serpillière ou du sac : l'autre s'arrête d'abord. L'amont affichait déjà le nouveau ; l'arrêt
    refusé, il restait affiché en cours."""
    for asked, prop, running, stop in (
        ("self.status.drying_available and not self.status.drying", "SELF_WASH_BASE_STATUS", "drying_dust_bag", "stop_dust_bag_drying"),
        ("self.status.dust_bag_drying_available and not self.status.drying_dust_bag", "DUST_BAG_DRYING_STATUS", "drying", "stop_drying"),
    ):
        first = f"            if self.status.{running}:\n                self.{stop}()\n"
        t = replace_once(t, first, "", DEVICE)
        start = f"        if {asked}:\n            current = self.get_property(DreameVacuumProperty.{prop})\n"
        t = replace_once(t, start, start.replace("            current", f"{first}            current"), DEVICE)
    return t


def dismissed_warning(t: str) -> str:
    """Notification écartée par l'utilisateur : l'alerte est effacée au mieux, il n'attend pas de réponse."""
    where = "coordinator.py"
    t = regex_sub(t, r"self\._device\.clear_warning\(\)", "self._clear_warning()", where, 3)
    return replace_once(
        t,
        "    def _notification_dismiss_listener(self, type, data) -> None:\n",
        "    def _clear_warning(self) -> None:\n"
        "        try:\n"
        "            self._device.clear_warning()\n"
        "        except DeviceException as ex:\n"
        '            LOGGER.warning("Warning not cleared on the robot: %s", ex)\n'
        "\n"
        "    def _notification_dismiss_listener(self, type, data) -> None:\n",
        where,
    )


def cut(t: str, start: str, end: str, new: str) -> str:
    """Remplace un passage entier, de `start` à `end` compris, chacun présent une seule fois."""
    if t.count(start) != 1 or t.count(end) != 1 or t.index(end) < t.index(start):
        fail(f"passage introuvable ou ambigu dans {DEVICE} : {start.strip()[:60]!r}")
    return t[: t.index(start)] + new + t[t.index(end) + len(end) :]
