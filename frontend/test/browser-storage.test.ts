// Choix retenus par le navigateur : lus et écrits ; stockage bloqué : rien n'est retenu, aucune erreur.

import { afterEach, describe, expect, it, vi } from "vitest";
import { readStored, removeStored, writeStored } from "../src/browser-storage";

afterEach(() => vi.unstubAllGlobals());

describe("stockage du navigateur", () => {
  it("valeur écrite, relue puis oubliée", () => {
    const data = new Map<string, string>();
    vi.stubGlobal("localStorage", {
      getItem: (k: string) => data.get(k) ?? null,
      setItem: (k: string, v: string) => void data.set(k, v),
      removeItem: (k: string) => void data.delete(k),
    });
    expect(readStored("robot")).toBeNull();
    writeStored("robot", "r2");
    expect(readStored("robot")).toBe("r2");
    removeStored("robot");
    expect(readStored("robot")).toBeNull();
  });

  it("bloqué ou plein : aucune erreur, valeur inconnue", () => {
    const refuse = () => {
      throw new DOMException("refusé", "SecurityError");
    };
    vi.stubGlobal("localStorage", { getItem: refuse, setItem: refuse, removeItem: refuse });
    expect(readStored("robot")).toBeNull();
    expect(() => writeStored("robot", "r2")).not.toThrow();
    expect(() => removeStored("robot")).not.toThrow();
  });
});
