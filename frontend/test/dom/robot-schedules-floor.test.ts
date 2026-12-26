// @vitest-environment happy-dom
// Programmations du robot : carte en direct numérotée autrement que son étage enregistré (cas
// normal d'un robot), suppression refusée.

import { afterEach, beforeAll, expect, it, vi } from "vitest";
import { loadLanguage, type StringKey } from "../../src/i18n";
import type { MapTapDetail } from "../../src/map/map-view";
import { MapModel, type RawMap } from "../../src/map/model";
import "../../src/views/robot-schedules-block";
import type { MapState } from "../../src/views/section";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Block = HTMLElement & { updateComplete: Promise<boolean>; onMapTap(detail: MapTapDetail): void; mapState(): MapState };

const RAW = { size: [0, 0, 0, 0, 100, 100, 50, 0, [0, 0, 0, 0], null], data: { "1": [0, 0, 100] }, map_id: 17, saved_map_id: 3, segments: [] } as unknown as RawMap;
const TASK = { id: 2, enabled: true, invalid: false, time: "10:30", repeats: "1111111", once: false, map_id: "0", suction_level: 3, water_volume: 3, options: null };

const mount = async (schedule: unknown[]) => {
  const { hass, callWS } = fakeHass({
    states: [entity("vacuum.robot", "docked", { schedule, timezone: "Europe/Paris" })],
    ws: { "dreame_control/robot_schedule/save": { id: 9 } },
  });
  const el = document.createElement("dc-robot-schedules") as Block;
  Object.assign(el, { hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }), model: new MapModel(RAW, {}) });
  document.body.append(el);
  await settle(el);
  el.shadowRoot!.querySelector<HTMLButtonElement>("button.fold")!.click();
  await settle(el);
  return { el, callWS };
};
const press = async (el: Block, key: StringKey) => {
  buttonText(el.shadowRoot!, fr(key))!.click();
  await settle(el);
};

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  vi.unstubAllGlobals();
  document.body.innerHTML = "";
});

it("programmation de pièces : attachée à l'étage enregistré (3), pas au numéro de la carte en direct (17)", async () => {
  const { el, callWS } = await mount([]);
  await press(el, "new_robot_schedule");
  await press(el, "mode_rooms");
  el.onMapTap({ room: 4, mm: [0, 0] } as MapTapDetail);
  await settle(el);
  await press(el, "save");
  expect(callWS).toHaveBeenCalledWith(
    expect.objectContaining({ type: "dreame_control/robot_schedule/save", task: expect.objectContaining({ map_id: 3, rooms: [4] }) }),
  );
});

it("programmation de pièces de l'étage affiché : modifiable (ses pièces choisies), quel que soit le numéro de la carte en direct", async () => {
  const { el } = await mount([{ ...TASK, map_id: "3", options: ["4"] }]);
  el.shadowRoot!.querySelector<HTMLButtonElement>(".item .icon-button")!.click();
  await settle(el);
  expect([...el.mapState().selected]).toEqual([4]);
});

it("suppression refusée à la confirmation : la programmation reste dans le robot", async () => {
  const { el, callWS } = await mount([TASK]);
  const confirm = vi.fn(() => false);
  vi.stubGlobal("confirm", confirm);
  el.shadowRoot!.querySelector<HTMLButtonElement>(".item .icon-button")!.click();
  await settle(el);
  await press(el, "delete");
  expect(confirm).toHaveBeenCalledWith(fr("delete_schedule_confirm"));
  expect(callWS).not.toHaveBeenCalled();
});
