// Administrateur seulement si HA le dit : un utilisateur pas encore connu (premier affichage)
// n'appelle aucune fonction réservée (chaque refus compte comme une connexion ratée pour HA).

import { describe, expect, it } from "vitest";
import { isAdmin } from "../src/api";
import type { HomeAssistant } from "../src/ha-types";

const hass = (user: unknown) => ({ user }) as unknown as HomeAssistant;

describe("isAdmin", () => {
  it("vrai seulement pour un administrateur connu", () => {
    expect(isAdmin(hass({ is_admin: true }))).toBe(true);
    expect(isAdmin(hass({ is_admin: false }))).toBe(false);
    expect(isAdmin(hass(undefined))).toBe(false);
    expect(isAdmin(hass(null))).toBe(false);
    expect(isAdmin(undefined)).toBe(false);
  });
});
