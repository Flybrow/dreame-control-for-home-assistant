// @vitest-environment happy-dom
// Thème clair ou sombre d'après les couleurs affichées. Home Assistant tient pour clair un thème
// personnalisé sombre sans variante « dark », et ne dit rien du thème propre à une vue : carte claire sur
// fond sombre (ou l'inverse), icône des champs d'heure noire sur fond noir.

import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import { readPalette, type Palette } from "../../src/map/palette";
import "../../src/views/vacuum-view";
import type { DcVacuumView } from "../../src/views/vacuum-view";
import { FR, entity, fakeDevice, fakeHass } from "./fake-hass";
import { settle } from "./helpers";

interface Theme {
  text?: string;
  card?: string;
  page?: string;
}
const DARK: Theme = { text: "#e1e1e1", card: "#1c1c1c", page: "#111111" };
const LIGHT: Theme = { text: "#212121", card: "#ffffff", page: "#fafafa" };
const VARIABLES = { text: "--primary-text-color", card: "--card-background-color", page: "--primary-background-color" };

/** Couleurs du thème, posées sur la vue : happy-dom ne fait pas hériter les variables CSS. */
const setTheme = (el: HTMLElement, theme: Theme) => {
  for (const [key, name] of Object.entries(VARIABLES)) el.style.setProperty(name, theme[key as keyof Theme] ?? "");
};
/** Vue affichée avec ce thème, que Home Assistant déclare sombre ou non. */
const mount = async (theme: Theme, darkMode: boolean) => {
  const { hass } = fakeHass({ states: [entity("vacuum.robot", "docked")] });
  const el = document.createElement("dc-vacuum-view") as DcVacuumView;
  Object.assign(el, { hass: { ...hass, themes: { darkMode } }, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }), variant: "full" });
  setTheme(el, theme);
  document.body.append(el);
  await settle(el);
  return el;
};
/** Couleurs de la carte et des champs du navigateur retenues par la vue. */
const shown = (el: DcVacuumView) => {
  const palette = (el as unknown as { _palette: Palette })._palette;
  const map = (["light", "dark"] as const).find((mode) => readPalette(el, mode === "dark").wall === palette.wall);
  return { map, fields: el.style.colorScheme };
};

beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  // Canvas du navigateur, réduit à la lecture d'une couleur (hexadécimale ou rgba).
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({ fillStyle: "" } as never);
});
afterEach(() => {
  vi.restoreAllMocks();
  document.body.innerHTML = "";
});

describe("thème clair ou sombre", () => {
  it.each<[string, Theme, boolean, "dark" | "light"]>([
    ["sombre, que Home Assistant dit clair", DARK, false, "dark"],
    ["clair, propre à une vue d'un Home Assistant sombre", LIGHT, true, "light"],
    ["de nuit, texte rouge", { text: "#ff0000", card: "#0a0000", page: "#000000" }, false, "dark"],
    ["clair, texte gris", { text: "#888888", card: "#ffffff", page: "#f5f5f5" }, true, "light"],
    ["cartes translucides sur une image, texte blanc", { text: "#f5f5f5", card: "rgba(255, 255, 255, 0.1)", page: "#fafafa" }, false, "dark"],
    ["cartes translucides sur une page noire, texte rouge", { text: "#ff3b30", card: "rgba(255, 255, 255, 0.1)", page: "#000000" }, false, "dark"],
    ["texte inconnu, déclaré sombre", { card: "#ffffff" }, true, "dark"],
    ["cartes inconnues, déclaré clair", { text: "#e1e1e1" }, false, "light"],
  ])("thème %s : carte et champs assortis", async (_name, theme, darkMode, expected) => {
    expect(shown(await mount(theme, darkMode))).toEqual({ map: expected, fields: expected });
  });

  it("changement de thème : carte et champs suivent", async () => {
    const el = await mount(LIGHT, false);
    expect(shown(el)).toEqual({ map: "light", fields: "light" });
    setTheme(el, DARK);
    el.hass = { ...el.hass!, themes: { darkMode: false, theme: "midnight" } as never };
    await settle(el);
    expect(shown(el)).toEqual({ map: "dark", fields: "dark" });
  });
});
