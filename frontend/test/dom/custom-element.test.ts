// @vitest-environment happy-dom
// Bundle chargé deux fois dans la même page (mise à jour sans rechargement) : déclarer de nouveau
// nos éléments est sans effet (l'ancienne version reste). Le registre de la page, partagé avec
// Home Assistant et les autres intégrations, n'est jamais modifié.

import { readdirSync, readFileSync, statSync } from "node:fs";
import { basename, join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { customElement } from "../../src/custom-element";
import "../../src/index";

/** Avant tout import : registre de la page d'origine, et aucune requête (empreinte du bundle). */
const { define } = vi.hoisted(() => {
  globalThis.fetch = () => Promise.reject(new Error("hors ligne"));
  return { define: window.customElements.define };
});

const make = () => class extends HTMLElement {};

const files = (dir: string): string[] =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : path.endsWith(".ts") ? [path] : [];
  });

describe("déclaration de nos éléments", () => {
  it("première déclaration enregistrée, la deuxième est sans effet et sans erreur", () => {
    const first = make();
    customElement("dc-test-declare")(first);
    expect(() => customElement("dc-test-declare")(make())).not.toThrow();
    expect(customElements.get("dc-test-declare")).toBe(first);
    expect(document.createElement("dc-test-declare")).toBeInstanceOf(first);
  });

  it("bundle chargé : le registre de la page est intact", () => {
    expect(customElements.get("dreame-control-panel")).toBeDefined();
    expect(window.customElements.define).toBe(define);
  });

  it("bundle entier chargé une deuxième fois : aucune erreur, l'ancienne version reste", async () => {
    const first = customElements.get("dreame-control-panel");
    vi.resetModules();
    await expect(import("../../src/index")).resolves.toBeDefined();
    expect(customElements.get("dreame-control-panel")).toBe(first);
  }, 30_000);

  it("tous nos éléments passent par ce décorateur, onglets chargés à la demande compris", () => {
    const direct = files(join(__dirname, "../../src")).filter((p) =>
      /customElements\.define\(|\bcustomElement\b[^"\n]*from "lit\//.test(readFileSync(p, "utf8")),
    );
    expect(direct.map((p) => basename(p))).toEqual(["custom-element.ts"]);
  });
});
