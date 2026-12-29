"""Commandes que le pilote envoie sans attendre : elles rendent la réponse du robot à venir (`control/` l'attend,
voir robot_ops.answered), pour le bon contenu. Avec le vrai transport : test_refused_commands."""

from types import SimpleNamespace

from custom_components.dreame_control.dreame.device import DreameVacuumDevice


def _fake(sent):
    return SimpleNamespace(
        status=SimpleNamespace(
            has_temporary_map=False,
            current_map=SimpleNamespace(map_id=17),
            map_data_list={3: object()},
        ),
        _map_manager=SimpleNamespace(
            editor=SimpleNamespace(
                set_segment_name=lambda segment, segment_type, name: {segment: {"name": name, "type": segment_type}},
                set_map_name=lambda map_id, name: None,
            )
        ),
        update_map_data_async=lambda parameters: sent.append(parameters) or "réponse à venir",
    )


def test_segment_name_gives_the_answer_to_come():
    sent = []
    assert DreameVacuumDevice.set_segment_name(_fake(sent), 4, 0, "Bureau") == "réponse à venir"
    assert sent == [{"nsr": {4: {"name": "Bureau", "type": 0}}, "mapid": 17}]


def test_map_name_gives_the_answer_to_come():
    sent = []
    assert DreameVacuumDevice.rename_map(_fake(sent), 3, "Étage") == "réponse à venir"
    assert sent == [{"nrism": {3: {"name": "Étage"}}}]


def test_restricted_zone_gives_the_answer_to_come():
    sent = []
    fake = _fake(sent)
    fake._map_manager = fake.status.current_map = None
    assert DreameVacuumDevice.set_restricted_zone(fake, [], [[0, 0, 1, 1]], []) == "réponse à venir"
    assert sent == [{"vw": {"line": [], "rect": [[0, 0, 1, 1]], "mop": []}}]


def test_cleaning_history_attribute_still_exists_upstream():
    # websocket_api.history_index lit l'attribut privé status._cleaning_history : s'il était
    # renommé en amont, toute carte d'historique datée répondrait « introuvable » sans erreur.
    import inspect

    from custom_components.dreame_control.dreame.device import DreameVacuumDeviceStatus

    from custom_components.dreame_control.dreame.types import CleaningHistory

    assert "self._cleaning_history = None" in inspect.getsource(DreameVacuumDeviceStatus.__init__)
    history = inspect.getsource(DreameVacuumDevice._request_cleaning_history)
    assert "self.status._cleaning_history = cleaning_history" in history
    # Chaque nettoyage est daté : history_index compare cette date.
    assert "self.date" in inspect.getsource(CleaningHistory.__init__)
