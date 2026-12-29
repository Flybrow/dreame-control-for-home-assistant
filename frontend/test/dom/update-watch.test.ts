// @vitest-environment happy-dom
// Annonce d'une nouvelle version : empreinte du bundle relue à l'affichage, au retour sur la
// page, à la reconnexion et périodiquement, tant qu'un élément (panneau, carte) est affiché et
// que la page est visible ; bandeau « Recharger » affiché une seule fois, que l'on peut fermer ;
// HA injoignable ou page d'erreur : rien (nouvel essai plus tard).

import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import { FR, fr } from "./fake-hass";

// Point d'entrée du bundle sans ses éléments : seule la surveillance est testée ici.
vi.mock("../../src/card/card", () => ({ registerCard: () => undefined }));
vi.mock("../../src/card/tile-card", () => ({}));
vi.mock("../../src/panel/panel", () => ({}));

const EVERY = 5 * 60 * 1000;

/** Réponse du serveur aux demandes d'empreinte : l'empreinte servie, une page d'erreur, ou rien. */
let served: string | null | Error | { error: number; tag: string };
let fetchMock: ReturnType<typeof vi.fn>;
/** Écouteurs « ready » de la connexion à Home Assistant. */
let ready: Set<() => void>;
let hidden: boolean;
/** Remet la page à zéro après le test (un module neuf par test : l'ancien ne doit plus écouter). */
let shown: Array<() => void>;

const flush = () => vi.advanceTimersByTimeAsync(0);
const toast = () => document.body.querySelector<HTMLElement>('[role="status"]');
const button = (label: string) => [...toast()!.querySelectorAll("button")].find((b) => (b.getAttribute("aria-label") ?? b.textContent!.trim()) === label)!;
const setHidden = async (value: boolean) => {
  hidden = value;
  document.dispatchEvent(new Event("visibilitychange"));
  await flush();
};

/** Panneau ou carte affiché, avec sa vraie liste de robots (c'est elle qui lance la surveillance). */
const show = async () => {
  const { DevicesController } = await import("../../src/devices-controller");
  const hass = {
    ...FR,
    callWS: async () => [],
    connection: { addEventListener: (_e: string, cb: () => void) => ready.add(cb), removeEventListener: (_e: string, cb: () => void) => ready.delete(cb) },
  } as unknown as HomeAssistant;
  const host = { hass, isConnected: true, addController: () => undefined, requestUpdate: () => undefined, addEventListener: () => undefined, removeEventListener: () => undefined };
  const list = new DevicesController(host as never);
  list.hostConnected();
  list.hostUpdate();
  await flush();
  const hide = () => {
    host.isConnected = false;
    list.hostDisconnected();
  };
  shown.push(hide);
  return { hide, update: () => list.hostUpdate() };
};

beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  vi.resetModules();
  vi.useFakeTimers();
  served = '"a"';
  ready = new Set();
  hidden = false;
  shown = [];
  Object.defineProperty(document, "hidden", { configurable: true, get: () => hidden });
  fetchMock = vi.fn(async () => {
    if (served instanceof Error) throw served;
    const failed = typeof served === "object" && served ? served : undefined;
    const tag = failed ? failed.tag : served;
    return { ok: !failed, status: failed?.error ?? 200, headers: { get: (h: string) => (h === "etag" ? tag : null) } };
  });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  shown.forEach((hide) => hide());
  delete (document as unknown as { hidden?: boolean }).hidden;
  vi.useRealTimers();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  document.body.innerHTML = "";
});

describe("surveillance des mises à jour", () => {
  it("lancée une seule fois par page ; empreinte lue sans télécharger le bundle", async () => {
    const first = await show();
    first.update();
    await show();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    // En-têtes seuls : demandé à chaque page de HA, le fichier ne doit pas être renvoyé.
    expect(fetchMock).toHaveBeenCalledWith("/dreame_control_static/dreame-control.js", { method: "HEAD", cache: "no-cache" });
    await vi.advanceTimersByTimeAsync(EVERY);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("retour sur la page, même empreinte : rien ; empreinte changée : bandeau, une seule fois", async () => {
    await show();
    await setHidden(false);
    expect(toast()).toBeNull();
    served = '"b"';
    await setHidden(false);
    expect(toast()!.querySelector("span")!.textContent).toBe(fr("update_available"));
    expect(button(fr("reload"))).toBeTruthy();
    served = '"c"';
    await setHidden(false);
    await vi.advanceTimersByTimeAsync(EVERY);
    expect(document.body.querySelectorAll('[role="status"]')).toHaveLength(1);
  });

  it("mise à jour avant le premier affichage : bandeau dès qu'un élément s'affiche", async () => {
    // Page de HA ouverte sur un autre tableau de bord : le bundle est chargé, rien ne s'affiche.
    await import("../../src/index");
    await flush();
    served = '"b"';
    await vi.advanceTimersByTimeAsync(3 * EVERY);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    await show();
    expect(toast()).not.toBeNull();
  });

  it("dernier élément retiré de la page : plus aucune vérification ; affiché de nouveau : elle reprend aussitôt", async () => {
    const panel = await show();
    const card = await show();
    panel.hide();
    await vi.advanceTimersByTimeAsync(EVERY);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    card.hide();
    expect(ready.size).toBe(0);
    await vi.advanceTimersByTimeAsync(4 * EVERY);
    await setHidden(false);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    served = '"b"';
    await show();
    expect(toast()).not.toBeNull();
  });

  it("page cachée : plus de vérification, même périodique ; visible de nouveau : reprise aussitôt", async () => {
    await show();
    await setHidden(true);
    await vi.advanceTimersByTimeAsync(4 * EVERY);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    await setHidden(false);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await vi.advanceTimersByTimeAsync(EVERY);
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("reconnexion à HA : vérification 5 s plus tard", async () => {
    await show();
    served = '"b"';
    [...ready].forEach((cb) => cb());
    await vi.advanceTimersByTimeAsync(4_999);
    expect(toast()).toBeNull();
    await vi.advanceTimersByTimeAsync(1);
    expect(toast()).not.toBeNull();
  });

  it("HA injoignable au chargement : l'empreinte suivante sert de référence, sans bandeau", async () => {
    served = new Error("hors ligne");
    await show();
    served = '"b"';
    await setHidden(false);
    expect(toast()).toBeNull();
    // Nouvel échec : ignoré, pas d'erreur.
    served = new Error("hors ligne");
    await setHidden(false);
    served = '"b"';
    await setHidden(false);
    expect(toast()).toBeNull();
    served = '"c"';
    await setHidden(false);
    expect(toast()).not.toBeNull();
  });

  it("page d'erreur d'un proxy pendant un redémarrage, avec sa propre empreinte : pas une mise à jour", async () => {
    await show();
    served = { error: 502, tag: '"page-d-erreur"' };
    await setHidden(false);
    expect(toast()).toBeNull();
    served = '"a"';
    await setHidden(false);
    expect(toast()).toBeNull();
  });
});

describe("bandeau", () => {
  const announce = async () => {
    await show();
    served = '"b"';
    await setHidden(false);
  };

  it("« Recharger » recharge la page", async () => {
    const reload = vi.fn();
    vi.spyOn(window, "location", "get").mockReturnValue({ ...window.location, reload } as unknown as Location);
    await announce();
    button(fr("reload")).click();
    expect(reload).toHaveBeenCalled();
  });

  it("« Fermer » : retiré, et pas proposé de nouveau", async () => {
    await announce();
    button(fr("close")).click();
    expect(toast()).toBeNull();
    await setHidden(false);
    await vi.advanceTimersByTimeAsync(EVERY);
    await show();
    expect(toast()).toBeNull();
  });
});
