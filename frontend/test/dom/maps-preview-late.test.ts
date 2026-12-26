// @vitest-environment happy-dom
// Cartes, aperçu d'une version : le premier se termine pendant que le second charge encore.

import { afterEach, beforeAll, expect, it } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/maps-panel";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

const RAW = { size: [0, 0, 0, 0, 10, 10, 50, 0, [0, 0, 0, 0], null], data: {}, map_id: 3, segments: [] };
const recovery = [0, 1].map((index) => ({ index, ts: null, type: "edited", name: `r${index}` }));
const LIST = { maps: [{ map_id: 3, map_index: 3, custom_name: "Étage 3", selected: true, recovery }], multi_map: true, can_recover: true, running: false };

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
});

it("deux aperçus demandés coup sur coup : « Restaurer » reste grisé jusqu'à la fin du second", async () => {
  const pending: Record<number, () => void> = {};
  const { hass } = fakeHass({
    states: [entity("vacuum.robot", "docked")],
    ws: {
      "dreame_control/maps/list": LIST,
      "dreame_control/map/recovery": (m: Record<string, unknown>) => new Promise((r) => (pending[m.index as number] = () => r({ map: RAW, names: {} }))),
    },
  });
  const el = document.createElement("dc-maps-panel") as HTMLElement & { updateComplete: Promise<boolean> };
  Object.assign(el, { hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }) });
  document.body.append(el);
  await settle(el);
  const restore = () => buttonText(el.shadowRoot!, fr("restore")) as HTMLButtonElement;
  for (const index of [0, 1]) {
    el.shadowRoot!.querySelectorAll<HTMLButtonElement>("button.row-button")[index].click();
    await settle(el);
  }
  pending[0]();
  await settle(el);
  expect(restore().disabled).toBe(true);
  pending[1]();
  await settle(el);
  expect(restore().disabled).toBe(false);
});
