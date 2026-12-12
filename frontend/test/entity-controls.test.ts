// Réglages : choix accessibles et menu déroulant honnête pour un état inconnu.

import { describe, expect, it } from "vitest";
import type { HassEntity, HomeAssistant } from "../src/ha-types";
import { entityLabel, renderEntityControl } from "../src/views/entity-controls";

/** Texte statique d'un gabarit Lit (sous-gabarits compris), sans rendu DOM. */
const markup = (value: unknown): string => {
  if (Array.isArray(value)) return value.map(markup).join("");
  const t = value as { strings?: readonly string[]; values?: unknown[] } | null;
  if (t && t.strings && t.values) return t.strings.map((s, i) => s + (i < t.values!.length ? markup(t.values![i]) : "")).join("");
  return typeof value === "string" ? value : "";
};

const hass = {} as HomeAssistant;
const select = (state: string, options: string[]): HassEntity =>
  ({ entity_id: "select.robot_mode", state, attributes: { options } }) as unknown as HassEntity;

describe("renderEntityControl (select)", () => {
  it("choix en boutons : groupe nommé pour les lecteurs d'écran", () => {
    const html = markup(renderEntityControl(hass, select("a", ["a", "b"]), "Mode"));
    expect(html).toMatch(/class="segmented" role="group" aria-label=/);
  });

  it("menu déroulant : option vide désactivée si l'état est inconnu, absente sinon", () => {
    const options = ["a", "b", "c", "d", "e"];
    expect(markup(renderEntityControl(hass, select("unknown", options), "Mode"))).toContain('<option value="" disabled selected>');
    expect(markup(renderEntityControl(hass, select("c", options), "Mode"))).not.toContain('<option value="" disabled selected>');
  });
});

describe("entityLabel", () => {
  const named = (friendly_name: string): HassEntity => ({ entity_id: "select.x", state: "a", attributes: { friendly_name } }) as unknown as HassEntity;

  it("appareil renommé dans HA : son nouveau nom est retiré (pas seulement le titre de l'intégration)", () => {
    const device = { name: "DreameBot D10 Plus", device_name: "Dreame D10 Plus" };
    expect(entityLabel(named("Dreame D10 Plus Mode de nettoyage"), device)).toBe("Mode de nettoyage");
    expect(entityLabel(named("DreameBot D10 Plus Volume d'eau"), device)).toBe("Volume d'eau");
  });

  it("nom d'origine, minuscule relevée ; sans préfixe ou sans appareil : nom complet", () => {
    expect(entityLabel(named("Robot aspiration"), { name: "Robot" })).toBe("Aspiration");
    expect(entityLabel(named("Autre chose"), { name: "Robot", device_name: null })).toBe("Autre chose");
    expect(entityLabel(named("Robot aspiration"))).toBe("Robot aspiration");
    expect(entityLabel({ entity_id: "select.y", state: "a", attributes: {} } as unknown as HassEntity, { name: "Robot" })).toBe("select.y");
  });
});
