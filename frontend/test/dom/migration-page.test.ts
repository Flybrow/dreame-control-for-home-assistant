// @vitest-environment happy-dom
// Bascule depuis Dreame Vacuum, côté page : relue après la bascule, bouton bloqué tant que le
// registre n'est pas lu, un seul robot dans Dreame Vacuum.

import { afterEach, beforeAll, expect, it, vi } from "vitest";
import { DEVICES_CHANGED } from "../../src/api";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/migration-card";
import { sourceRefsOf } from "../../src/views/migration-rules";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

const PLAN = { available: true, source_title: "Dreame Vacuum", renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }], unmatched: [] };

const mount = async (registry: () => Promise<unknown>) => {
  const { hass } = fakeHass({
    states: [entity("vacuum.robot_2", "docked")],
    ws: {
      "search/related": { automation: [] },
      "dreame_control/migration/plan": PLAN,
      "config/entity_registry/list": registry,
      "dreame_control/migration/run": { renamed: 1, failed: [] },
    },
  });
  const el = document.createElement("dc-migration-card") as HTMLElement & { updateComplete: Promise<boolean> };
  Object.assign(el, { hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot_2" } }, { device_ids: ["d1"] }) });
  document.body.append(el);
  await settle(el, 10);
  return { el, run: () => buttonText(el.shadowRoot!, fr("migration_run"))! };
};

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
  localStorage.clear();
  vi.unstubAllGlobals();
});

it("bascule faite : la page est prévenue (entités renommées), sinon elle viserait les anciens identifiants", async () => {
  vi.stubGlobal("confirm", () => true);
  const { el, run } = await mount(async () => []);
  // Écouté sur la page, comme le font chaque carte (DevicesController) et la fenêtre.
  const changed = vi.fn();
  window.addEventListener(DEVICES_CHANGED, changed);
  run().click();
  await settle(el, 10);
  expect(changed).toHaveBeenCalledTimes(1);
  window.removeEventListener(DEVICES_CHANGED, changed);
});

it("registre pas encore lu : bascule pas encore proposée (appareil Dreame Vacuum inconnu)", async () => {
  let answer!: (entries: unknown[]) => void;
  const { el, run } = await mount(() => new Promise((r) => (answer = r)));
  expect(run().disabled).toBe(true);
  answer([]);
  await settle(el, 10);
  expect(run().disabled).toBe(false);
});

it("un seul robot dans Dreame Vacuum : aucun autre robot annoncé (ses déclencheurs d'événements sont réécrits)", () => {
  const entries = [{ id: "r1", entity_id: "vacuum.robot", platform: "dreame_vacuum", device_id: "dv_device" }];
  expect(sourceRefsOf(entries, ["dv_device"]).otherRobots).toBe(false);
});
