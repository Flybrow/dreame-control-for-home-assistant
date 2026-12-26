// @vitest-environment happy-dom
// Gestion des cartes : liste illisible (erreur affichée, « Recharger »), et un aperçu qui finit
// pendant une action en cours ne réactive pas les boutons de cette action.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/maps-panel";
import type { DeviceInfo } from "../../src/api";
import type { HomeAssistant } from "../../src/ha-types";
import { settle } from "./helpers";

const map = (map_id: number, selected: boolean) => ({
  map_id,
  map_index: map_id,
  custom_name: `Étage ${map_id}`,
  selected,
  recovery: [{ index: 0, ts: 1700000000, type: "edited", name: "r0" }],
});
const LIST = { maps: [map(3, true), map(4, false)], multi_map: true, can_recover: true, running: false };
const RAW = { size: [0, 0, 0, 0, 10, 10, 50, 0, [0, 0, 0, 0], null], data: {}, map_id: 3, segments: [] };

type Panel = HTMLElement & { updateComplete: Promise<boolean> };

const mount = async (callWS: (msg: Record<string, unknown>) => Promise<unknown>, attributes: Record<string, unknown> = {}) => {
  const hass = {
    user: { is_admin: true },
    language: "fr",
    locale: { language: "fr" },
    states: { "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes } },
    callWS,
  } as unknown as HomeAssistant;
  const device = { entry_id: "e1", name: "Robot", device_ids: ["d1"], entities: { vacuum: { vacuum: "vacuum.robot" } } } as unknown as DeviceInfo;
  const el = document.createElement("dc-maps-panel") as Panel;
  Object.assign(el, { hass, device });
  document.body.append(el);
  await settle(el);
  return el;
};
const buttons = (el: Panel) => [...el.shadowRoot!.querySelectorAll<HTMLButtonElement>("button")];
const button = (el: Panel, text: string) => buttons(el).find((b) => b.textContent!.trim() === text);

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
  vi.unstubAllGlobals();
});

describe("gestion des cartes : états", () => {
  it("liste illisible : l'erreur s'affiche (pas « … » sans fin) et « Recharger » la relit", async () => {
    let fail = true;
    const el = await mount(async (msg) => {
      if (msg.type !== "dreame_control/maps/list") return null;
      if (fail) throw { code: "offline", message: "robot injoignable" };
      return LIST;
    });
    expect(el.shadowRoot!.textContent).not.toBe("…");
    expect(el.shadowRoot!.querySelector(".message.error, .error")).not.toBeNull();
    fail = false;
    button(el, "Recharger")!.click();
    await settle(el);
    expect(buttons(el).filter((b) => b.classList.contains("danger"))).toHaveLength(2);
  });

  it("carte changée ailleurs (appli, autre écran) : « Carte active » et « Utiliser » suivent", async () => {
    let selected = 3;
    const list = async (msg: Record<string, unknown>) => (msg.type === "dreame_control/maps/list" ? { ...LIST, maps: [map(3, selected === 3), map(4, selected === 4)] } : null);
    const el = await mount(list, { selected_map_id: 3 });
    const active = () =>
      [...el.shadowRoot!.querySelectorAll(".item")].filter((row) => row.querySelector(".sub")?.textContent === "Carte active").map((row) => row.querySelector(".title")!.textContent);
    expect(active()).toEqual(["Étage 3"]);
    selected = 4;
    const { hass } = el as unknown as { hass: HomeAssistant };
    Object.assign(el, { hass: { ...hass, states: { "vacuum.robot": { ...hass.states["vacuum.robot"], attributes: { selected_map_id: 4 } } } } });
    await settle(el);
    expect(active()).toEqual(["Étage 4"]);
    expect(button(el, "Utiliser")!.closest(".item")!.querySelector(".title")!.textContent).toBe("Étage 3");
  });

  it.each([
    ["cartographie, que Home Assistant dit « à la base »", { started: true, mapping: true }],
    ["recharge au milieu d'un nettoyage", { started: true }],
  ])("%s : une tâche est en cours, pas de nouvelle cartographie (le serveur la refuserait)", async (_name, attributes) => {
    const list = async (msg: Record<string, unknown>) => (msg.type === "dreame_control/maps/list" ? LIST : null);
    const busy = await mount(list, attributes);
    expect(button(busy, "Nouvelle cartographie rapide")!.disabled).toBe(true);
    expect(busy.shadowRoot!.textContent).toContain("indisponibles pendant un nettoyage");
    const free = await mount(list, { started: false });
    expect(button(free, "Nouvelle cartographie rapide")!.disabled).toBe(false);
  });

  it("aperçu terminé pendant « Utiliser » (changement de carte) : les boutons restent bloqués jusqu'à la fin de l'action", async () => {
    vi.stubGlobal("confirm", () => true);
    let finishSelect: () => void = () => undefined;
    const el = await mount(async (msg) => {
      if (msg.type === "dreame_control/maps/list") return LIST;
      if (msg.type === "dreame_control/maps/action") return new Promise((r) => (finishSelect = () => r({ confirmed: true })));
      if (msg.type === "dreame_control/map/recovery") return { map: RAW, names: {} };
      return null;
    });
    button(el, "Utiliser")!.click();
    await settle(el);
    const deleteButton = () => buttons(el).find((b) => b.classList.contains("danger"))!;
    expect(deleteButton().disabled).toBe(true);
    // Aperçu d'une version pendant que le robot change de carte.
    el.shadowRoot!.querySelector<HTMLButtonElement>("button.row-button")!.click();
    await settle(el);
    expect(deleteButton().disabled).toBe(true);
    finishSelect();
    await settle(el);
    expect(deleteButton().disabled).toBe(false);
  });
});
