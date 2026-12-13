import { describe, expect, it } from "vitest";
import { sectionStyles } from "../src/views/styles";

// Carte Lovelace : les sections repliables doivent se reconnaître (encadré teinté, chevron en
// pastille) ; la page dédiée (attribut console) garde ses cartes.
describe("Sections repliables sur la carte", () => {
  const css = sectionStyles.cssText;

  it("encadre le bloc d'une section repliable, hors page dédiée", () => {
    expect(css).toMatch(/:host\(:not\(\[console\]\)\) \.block:has\(> \.fold-title\) \{[^}]*border-radius: 12px[^}]*background/);
  });

  it("met le chevron dans une pastille, hors page dédiée", () => {
    expect(css).toMatch(/:host\(:not\(\[console\]\)\) \.fold \.chevron \{[^}]*border-radius: 50%[^}]*background/);
  });
});
