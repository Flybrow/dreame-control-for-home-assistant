// @vitest-environment happy-dom
// Seuil d'usure changé dans les réglages : toute la page l'applique (fenêtre de la tuile rouverte,
// autre carte), même si l'onglet est quitté avant la réponse du serveur. Vrais éléments.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";

vi.mock("../../src/update-check", () => ({ watchUpdates: () => undefined, unwatchUpdates: () => undefined }));

import "../../src/card/card";
import "../../src/card/tile-card";
import type { DcPopup } from "../../src/card/popup";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/settings-section";
import { settle } from "./helpers";
import { FR, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type View = HTMLElement & { updateComplete: Promise<boolean> };
type Card = View & { hass: HomeAssistant; setConfig(config: unknown): void };

const BRUSH = "sensor.robot_main_brush_left";

/** Serveur : garde le seuil et le donne avec la liste des robots. */
const server = () => {
  const saved = { notify_targets: [], notify_finished: false, notify_error: false, notify_consumable: false, todo_entity: null, consumable_threshold: 10 };
  const devices = () => [fakeDevice({ vacuum: { vacuum: "vacuum.robot" }, sensor: { main_brush_left: BRUSH } }, { wear_threshold: saved.consumable_threshold })];
  let hold: Promise<void> | undefined;
  const fake = fakeHass({
    states: [entity("vacuum.robot", "docked"), entity(BRUSH, "25", { unit_of_measurement: "%", friendly_name: "Robot brosse" })],
    ws: {
      "dreame_control/devices": devices,
      "dreame_control/settings/get": () => ({ settings: { ...saved }, notify_services: [], todo_entities: [] }),
      "dreame_control/settings/set": async (m: Record<string, unknown>) => {
        await hold;
        return { ...Object.assign(saved, m.settings) };
      },
      "dreame_control/migration/plan": { available: false },
      "search/related": {},
    },
  });
  fake.hass.themes = { darkMode: false };
  /** Réponse à l'enregistrement retenue jusqu'à l'appel de la fonction renvoyée. */
  const holdAnswer = () => {
    let release!: () => void;
    hold = new Promise((resolve) => (release = resolve));
    return release;
  };
  return { ...fake, saved, holdAnswer };
};

/** Premier élément trouvé, ombres comprises. */
const deep = <T extends HTMLElement>(root: ParentNode, selector: string): T | undefined => {
  for (const el of root.querySelectorAll<HTMLElement>("*")) {
    if (el.matches(selector)) return el as T;
    const inner = el.shadowRoot && deep<T>(el.shadowRoot, selector);
    if (inner) return inner;
  }
  return undefined;
};
const add = async (tag: string, config: object, hass: HomeAssistant) => {
  const el = document.createElement(tag) as Card;
  el.setConfig({ type: `custom:${tag}`, ...config });
  el.hass = hass;
  document.body.append(el);
  await settle(el, 12);
  return el;
};
const goTo = async (view: View, key: "section_settings" | "section_clean" | "section_maintenance") => {
  [...view.shadowRoot!.querySelectorAll<HTMLButtonElement>('[role="tab"]')].find((t) => t.textContent!.trim() === fr(key))!.click();
  await settle(view, 12);
};
const choose = (view: View, value: string) => {
  const select = deep<HTMLSelectElement>(deep(view.shadowRoot!, "dc-notifications-card")!.shadowRoot!, `select[aria-label="${fr("wear_threshold")}"]`)!;
  select.value = value;
  select.dispatchEvent(new Event("change"));
};
/** Alertes de la vue « Contrôle », et brosse de l'onglet Entretien montrée comme usée. */
const care = (view: View) => deep(view.shadowRoot!, "dc-care-card")!.shadowRoot!.textContent!;
const worn = (card: View) =>
  deep(deep(card.shadowRoot!, "dc-maintenance-section")!.shadowRoot!, ".bar div")!.getAttribute("style")!.includes("--error-color");

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.querySelector<DcPopup>("dc-popup")?.close();
  document.body.innerHTML = "";
  localStorage.clear();
});

describe("seuil d'usure changé", () => {
  it("dans la fenêtre de la tuile : appliqué dans la fenêtre, à sa réouverture, et par l'autre carte de la page", async () => {
    const { hass, saved } = server();
    const tile = await add("dreame-control-tile-card", {}, hass);
    const card = await add("dreame-control-card", { tabs: ["maintenance"] }, hass);
    const open = async () => {
      tile.shadowRoot!.querySelector<HTMLElement>("ha-card")!.click();
      const popup = document.querySelector<DcPopup>("dc-popup")!;
      await settle(popup, 12);
      return popup.shadowRoot!.querySelector<View>("dc-console-view")!;
    };
    let view = await open();
    expect(care(view)).toContain(fr("all_good"));
    expect(worn(card)).toBe(false);
    await goTo(view, "section_settings");
    choose(view, "30");
    await settle(view, 12);
    expect(saved.consumable_threshold).toBe(30);
    await goTo(view, "section_clean");
    expect(care(view)).toContain("25 %");
    expect(worn(card)).toBe(true);
    document.querySelector<DcPopup>("dc-popup")!.close();
    view = await open();
    expect(care(view)).toContain("25 %");
  });

  it("onglet quitté avant la réponse du serveur : appliqué quand même", async () => {
    const { hass, holdAnswer } = server();
    const card = await add("dreame-control-card", { tabs: ["settings", "maintenance"] }, hass);
    const view = card.shadowRoot!.querySelector<View>("dc-vacuum-view")!;
    await goTo(view, "section_settings");
    const answer = holdAnswer();
    choose(view, "30");
    await goTo(view, "section_maintenance");
    expect(worn(card)).toBe(false);
    answer();
    await settle(view, 12);
    expect(worn(card)).toBe(true);
  });
});
