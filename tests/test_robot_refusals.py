"""Carte du robot modifiée : refus du robot rendu comme une erreur, sauvegarde passée au choix de l'utilisateur."""

from unittest.mock import patch

import pytest

from custom_components.dreame_control.control import editor_api, local_map, maps_api, robot_ops
from tests.helpers import answer_to_come, serving
from tests.test_editor_api import ENTRY, _device, _objects_device, client  # noqa: F401
from tests.test_maps_api import _connected_device
from tests.test_maps_api import _device as _map_device


@pytest.mark.parametrize("answer", [None, {"code": 80001}, [{"code": -8}]])
@pytest.mark.parametrize("edit", [{"op": "merge", "segments": [1, 2]}, {"op": "split", "segment": 1, "line": [0, 0, 100, 0]}])
async def test_rooms_edit_refused_by_the_robot_is_an_error(hass, client, edit, answer):  # noqa: F811
    """Fusion ou division refusée par le robot (ou sans réponse) : une erreur, jamais « envoyé »."""
    device, _ = _device()
    device.merge_segments = device.split_segments = lambda *_args: answer
    with serving(editor_api, device):
        await client.send_json({"id": 1, "type": "dreame_control/rooms/edit", "entry_id": ENTRY, "map_id": 3, **edit})
        msg = await client.receive_json()
    assert not msg["success"], msg
    assert msg["error"]["code"] == "refused", msg


async def test_map_objects_skip_backup_on_user_choice(hass, client):  # noqa: F811
    """« Continuer sans sauvegarde » (la sauvegarde vient d'échouer) : les objets sont écrits."""
    device, calls = _objects_device(backup_map=True)
    backups = []

    async def backup(_hass, _device, map_id):
        backups.append(map_id)

    with serving(editor_api, device), patch.object(editor_api, "backup_map", backup):
        await client.send_json(
            {"id": 1, "type": "dreame_control/map_objects/save", "entry_id": ENTRY, "map_id": 3, "curtains": [], "skip_backup": True}
        )
        msg = await client.receive_json()
    assert msg["success"], msg
    assert backups == [] and calls == [("set_curtain", [])]


@pytest.mark.parametrize("answer", [None, {"code": 80001}])
@pytest.mark.parametrize(("op", "method"), [("delete", "delete_map"), ("select", "set_selected_map")])
async def test_map_action_refused_by_the_robot_is_an_error(hass, hass_ws_client, op, method, answer):
    """Suppression ou changement de carte refusé (ou sans réponse) : une erreur, jamais une réussite.
    Suppression refusée : l'image de fond et les zones de la carte, toujours là, restent."""
    local = local_map.get_local_map(hass, "e")
    zone = {"id": "a1b2c3", "name": "Canapé", "x": 0, "y": 0, "width": 900, "height": 900, "angle": 0, "show_name": False}
    await local.async_set_zones(3, [zone])
    device = _connected_device()
    setattr(device, method, lambda _map_id: answer)
    maps_api.register(hass)
    ws = await hass_ws_client(hass)
    with serving(maps_api, device):
        await ws.send_json({"id": 1, "type": "dreame_control/maps/action", "entry_id": "e", "op": op, "map_id": 3})
        msg = await ws.receive_json()
    assert not msg["success"], msg
    assert msg["error"]["code"] == "refused", msg
    assert set(await local.async_floors()) == {"3"}


async def test_restore_without_backup_on_user_choice(hass):
    """« Restaurer sans sauvegarde » (la sauvegarde vient d'échouer) : la version est restaurée."""
    device, _, restored = _map_device(["a", "b"])

    async def backup(_hass, _device, _map_id):
        raise robot_ops.RobotError("backup_failed", "no proof")

    with patch.object(maps_api, "backup_map", backup):
        await maps_api._restore(hass, device, {"index": 2, "map_id": 3, "skip_backup": True})
    assert restored == [(2, 3)]


@pytest.mark.parametrize("accepted", [True, None])
async def test_map_rename_confirmed_only_when_the_robot_accepts(hass, client, monkeypatch, accepted):  # noqa: F811
    """Nom de carte sans réponse du robot : rendu « non confirmé », comme celui d'une pièce."""
    monkeypatch.setattr(maps_api, "CONFIRM_TIMEOUT", 0.05)
    device, _calls = _device()
    device.rename_map = lambda _map_id, _name: answer_to_come(accepted)
    with serving(maps_api, device):
        await client.send_json(
            {"id": 1, "type": "dreame_control/maps/action", "entry_id": ENTRY, "op": "rename", "map_id": 3, "name": "Étage"}
        )
        msg = await client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {"confirmed": bool(accepted)}
