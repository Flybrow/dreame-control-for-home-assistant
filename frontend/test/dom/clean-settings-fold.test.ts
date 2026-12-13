// @vitest-environment happy-dom
// Onglet Nettoyage de la carte Lovelace : « Réglages du nettoyage » repliés par défaut, avec un
// résumé des réglages actuels ; la page Dreame Control (console) les garde dépliés, sans bouton.

import { afterEach, beforeAll, describe, expect, it } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/clean-section";
import type { HomeAssistant } from "../../src/ha-types";
import { settle } from "./helpers";

type Section = HTMLElement & { hass: unknown; device: unknown; updateComplete: Promise<boolean>; requestUpdate(): void };

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
});

const mount = async (console = false, selects = true) => {
  const el = document.createElement("dc-clean-section") as Section;
  el.toggleAttribute("console", console);
  const states: Record<string, unknown> = { "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes: {} } };
  if (selects) {
    states["select.robot_suction_level"] = { entity_id: "select.robot_suction_level", state: "turbo", attributes: { options: ["quiet", "turbo"] } };
    states["select.robot_water_volume"] = {
      entity_id: "select.robot_water_volume",
      state: "high",
      attributes: { options: ["low", "high"], friendly_name: "Dreame D10 Plus Volume d'eau" },
    };
  }
  el.hass = {
    language: "fr",
    locale: { language: "fr" },
    user: { is_admin: true },
    states,
    callService: async () => undefined,
    callWS: async () => null,
    formatEntityState: (_o: unknown, s: string) => `«${s}»`,
  };
  el.device = {
    entry_id: "e1",
    name: "DreameBot D10 Plus",
    device_name: "Dreame D10 Plus",
    entities: { vacuum: { vacuum: "vacuum.robot" }, select: { suction_level: "select.robot_suction_level", water_volume: "select.robot_water_volume" } },
  };
  document.body.append(el);
  await settle(el);
  return el;
};
const root = (el: Section) => el.shadowRoot!;
const fold = (el: Section) => root(el).querySelector<HTMLButtonElement>("button.fold");
const body = (el: Section) => root(el).querySelector<HTMLElement>("#dc-clean-settings");

describe("Réglages du nettoyage sur la carte Lovelace", () => {
  it("repliés par défaut : bouton fermé, réglages inertes, résumé des valeurs actuelles", async () => {
    const el = await mount();
    expect(fold(el)!.textContent).toContain("Réglages du nettoyage");
    // Encadré de la carte Lovelace (styles.ts) : l'en-tête repliable est un enfant direct du bloc.
    expect(root(el).querySelector(".block > .fold-title > button.fold")).toBe(fold(el));
    expect(fold(el)!.getAttribute("aria-expanded")).toBe("false");
    expect(fold(el)!.getAttribute("aria-controls")).toBe("dc-clean-settings");
    expect(body(el)!.classList.contains("open")).toBe(false);
    expect(body(el)!.hasAttribute("inert")).toBe(true);
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("«turbo» · «high»");
  });

  it("déplié au toucher : réglages accessibles (libellé sans le nom de l'appareil), résumé masqué ; replié de nouveau", async () => {
    const el = await mount();
    fold(el)!.click();
    await settle(el);
    expect(fold(el)!.getAttribute("aria-expanded")).toBe("true");
    expect(body(el)!.classList.contains("open")).toBe(true);
    expect(body(el)!.hasAttribute("inert")).toBe(false);
    expect(body(el)!.textContent).toContain("Volume d'eau");
    expect(body(el)!.textContent).not.toContain("Dreame D10 Plus");
    expect(root(el).querySelector(".fold-desc")).toBeNull();
    fold(el)!.click();
    await settle(el);
    expect(body(el)!.classList.contains("open")).toBe(false);
  });

  it("page Dreame Control (console) : réglages toujours affichés, sans bouton ni résumé", async () => {
    const el = await mount(true);
    expect(fold(el)).toBeNull();
    expect(root(el).querySelector(".fold-desc")).toBeNull();
    expect(root(el).textContent).toContain("Réglages du nettoyage");
    expect(root(el).textContent).toContain("Volume d'eau");
  });

  it("réglage à l'état inconnu : absent du résumé (pas de « Inconnu »)", async () => {
    const el = await mount();
    const hass = el.hass as { states: Record<string, { state: string }> };
    hass.states["select.robot_water_volume"].state = "unknown";
    el.requestUpdate();
    await settle(el);
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("«turbo»");
  });

  it("aucun réglage proposé par le robot : pas de section", async () => {
    const el = await mount(false, false);
    expect(fold(el)).toBeNull();
    expect(root(el).textContent).not.toContain("Réglages du nettoyage");
  });
});

describe("Passages rangés dans les réglages du nettoyage", () => {
  const button = (el: Section, text: string) =>
    [...root(el).querySelectorAll<HTMLButtonElement>("button")].find((b) => b.textContent!.trim() === text)!;
  const pieces = async (el: Section) => {
    button(el, "Pièces").click();
    await settle(el);
  };

  it("carte Lovelace : passages dans la section repliée (en tête), résumé « Passages 1× » puis le nombre choisi", async () => {
    const el = await mount();
    await pieces(el);
    expect(body(el)!.textContent).toContain("Passages");
    expect(body(el)!.querySelector(".fold-inner")!.firstElementChild!.textContent).toContain("Passages");
    // Hors de la section : seul le bloc Nettoyage, sans passages.
    expect(root(el).querySelector(".block")!.textContent).not.toContain("Passages");
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("Passages 1× · «turbo» · «high»");
    fold(el)!.click();
    await settle(el);
    button(el, "2×").click();
    fold(el)!.click();
    await settle(el);
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("Passages 2× · «turbo» · «high»");
  });

  it("page Dreame Control : passages dans le bloc des réglages, plus dans celui du nettoyage", async () => {
    const el = await mount(true);
    await pieces(el);
    const blocks = [...root(el).querySelectorAll(".block")];
    expect(blocks[0].textContent).not.toContain("Passages");
    expect(blocks.find((b) => b.textContent!.includes("Réglages du nettoyage"))!.textContent).toContain("Passages");
  });

  it("robot sans réglage d'aspiration ni de mode : la section existe pour les seuls passages", async () => {
    const el = await mount(false, false);
    await pieces(el);
    expect(fold(el)!.textContent).toContain("Réglages du nettoyage");
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("Passages 1×");
  });

  it("nettoyage complet sans carte : pas de passages, résumé sans eux", async () => {
    const el = await mount();
    expect(root(el).textContent).not.toContain("Passages");
    expect(root(el).querySelector(".fold-desc")!.textContent!.trim()).toBe("«turbo» · «high»");
  });
});
