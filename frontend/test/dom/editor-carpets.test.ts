// @vitest-environment happy-dom
// Éditeur, outil Tapis : liste des tapis (pièce, tapis détecté), type et nettoyage envoyés au
// robot ; étage affiché différent de celui du robot : rien n'est envoyé, la liste revient.

import { afterEach, beforeAll, describe, expect, it } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/editor-section";
import type { DcEditorSection } from "../../src/views/editor-section";
import type { DeviceInfo } from "../../src/api";
import type { MapModel } from "../../src/map/model";
import type { HomeAssistant } from "../../src/ha-types";
import { settle } from "./helpers";

const room = (id: number, name: string) => ({ id, name, order: 0, x: id * 1000, y: 0, hidden: false, floorMaterial: 0, floorDirection: null });
const model = {
  floorId: 3,
  rooms: [room(1, "Cuisine"), room(2, "Séjour")],
  noGo: [],
  noMop: [],
  walls: [],
  furnitures: [],
  carpets: [[[0, 0], [100, 0], [100, 100], [0, 100]]],
  carpetEllipses: [false],
  carpetInfo: [
    // Nettoyage 1 : au premier rendu, happy-dom se trompe d'option après la deuxième.
    { id: 7, objectType: 1, type: 6, cleaning: 1, x: 2000, y: 0 },
    { id: 9, objectType: 0, type: null, cleaning: null, x: 9000, y: 0 },
  ],
  toScreen: (x: number, y: number) => [x, y],
  roomAt: (x: number) => (x === 2000 ? 2 : 0),
} as unknown as MapModel;

const setup = async (opts: { selectedMap?: number; capabilities?: Record<string, boolean>; refused?: boolean } = {}) => {
  const sent: Record<string, unknown>[] = [];
  const hass = {
    user: { is_admin: true },
    language: "fr",
    locale: { language: "fr" },
    states: { "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes: { selected_map_id: opts.selectedMap ?? 3 } } },
    callWS: async (msg: Record<string, unknown>) => {
      sent.push(msg);
      if (opts.refused) throw new Error("refusé");
      return null;
    },
    callService: async () => undefined,
  } as unknown as HomeAssistant;
  const device = {
    entry_id: "e1",
    name: "Robot",
    model: null,
    firmware: null,
    capabilities: opts.capabilities ?? { carpet_type: true, carpet_recognition: true, floor_mats: true },
    entities: { vacuum: { vacuum: "vacuum.robot" } },
  } as unknown as DeviceInfo;
  const el = document.createElement("dc-editor-section") as DcEditorSection;
  Object.assign(el, { hass, device, model });
  document.body.append(el);
  await el.updateComplete;
  [...el.shadowRoot!.querySelectorAll<HTMLButtonElement>(".segmented button")].find((b) => b.textContent!.trim() === "Tapis")!.click();
  await el.updateComplete;
  return { el, sent };
};
const selects = (el: DcEditorSection) => [...el.shadowRoot!.querySelectorAll<HTMLSelectElement>(".list select")];
const pick = async (el: DcEditorSection, select: HTMLSelectElement, value: string) => {
  select.value = value;
  select.dispatchEvent(new Event("change"));
  await settle(el);
};

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
});

describe("éditeur : tapis", () => {
  it("chaque tapis : sa pièce, « détecté » si reconnu par le robot, type et nettoyage", async () => {
    const { el } = await setup();
    const titles = [...el.shadowRoot!.querySelectorAll(".list .title")].map((t) => t.textContent!.replace(/\s+/g, " ").trim());
    expect(titles).toEqual(["Tapis 1 · Séjour", "Tapis 2 (détecté)"]);
    const [type1, cleaning1, type2] = selects(el);
    expect(type1.value).toBe("6");
    expect(cleaning1.value).toBe("1");
    // Tapis de sol proposé (robot qui les gère) ; valeur inconnue : « — ».
    expect([...type1.options].map((o) => o.value)).toEqual(["5", "6", "7", "8"]);
    expect(type2.options[0].textContent).toBe("—");
  });

  it("type choisi : envoyé au robot avec l'étage affiché", async () => {
    const { el, sent } = await setup();
    await pick(el, selects(el)[0], "7");
    expect(sent).toEqual([{ type: "dreame_control/rooms/settings", entry_id: "e1", setting: "carpet_type", carpet_id: 7, object_type: 1, value: 7, map_id: 3 }]);
    await pick(el, selects(el)[3], "4");
    expect(sent[1]).toMatchObject({ setting: "carpet_cleaning", carpet_id: 9, object_type: 0, value: 4 });
    expect(el.shadowRoot!.textContent).toContain("Envoyé au robot");
  });

  it("autre étage sélectionné sur le robot : rien n'est envoyé, message, choix annulé", async () => {
    const { el, sent } = await setup({ selectedMap: 4 });
    const type1 = selects(el)[0];
    await pick(el, type1, "7");
    expect(sent).toEqual([]);
    expect(type1.value).toBe("6");
    expect(el.shadowRoot!.textContent).toContain("L'étage affiché n'est pas celui sélectionné");
  });

  it("refusé par le robot : message, la liste revient à la valeur de la carte", async () => {
    const { el, sent } = await setup({ refused: true });
    const type1 = selects(el)[0];
    await pick(el, type1, "7");
    expect(sent).toHaveLength(1);
    expect(type1.value).toBe("6");
    expect(el.shadowRoot!.textContent).toContain("refusé");
  });

  it("choisi ici, puis changé dans l'appli, puis revenu : la liste suit la carte", async () => {
    const { el } = await setup();
    await pick(el, selects(el)[0], "7");
    const [first, ...others] = model.carpetInfo;
    for (const type of [7, 6, 7]) {
      el.model = { ...model, carpetInfo: [{ ...first, type }, ...others] } as unknown as MapModel;
      await el.updateComplete;
      expect(selects(el)[0].value).toBe(String(type));
    }
  });

  it("robot sans réglage des tapis : pas de liste", async () => {
    const { el } = await setup({ capabilities: {} });
    expect(selects(el)).toEqual([]);
    expect(el.shadowRoot!.textContent).not.toContain("Tapis 1");
  });
});
