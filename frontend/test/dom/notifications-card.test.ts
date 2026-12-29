// @vitest-environment happy-dom
// Carte « Notifications » : réglages lus au serveur, chaque changement enregistré (valeurs
// renvoyées par le serveur affichées), refus → erreur et état réellement enregistré relu.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { DEVICES_CHANGED } from "../../src/api";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/notifications-card";
import { settle } from "./helpers";
import { FR, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Card = HTMLElement & { updateComplete: Promise<boolean> };

const settings = (patch: Record<string, unknown> = {}) => ({
  notify_targets: ["mobile_app_pixel_7"],
  notify_finished: true,
  notify_error: false,
  notify_consumable: true,
  todo_entity: null,
  consumable_threshold: 12,
  ...patch,
});
const payload = (patch: Record<string, unknown> = {}) => ({
  settings: settings(patch),
  notify_services: ["mobile_app_pixel_7", "mobile_app_ipad_salon"],
  todo_entities: ["todo.courses"],
});

/**
 * Serveur : garde les réglages, ne change que ceux reçus et les renvoie tous (comme le vrai).
 * Chaque réponse donne l'état au moment de la demande et arrive à son tour.
 */
const server = () => {
  const store = { saved: settings() as Record<string, unknown> };
  const answer = <T>(value: T) => new Promise<T>((resolve) => setTimeout(() => resolve(value), 0));
  const ws = {
    "dreame_control/settings/get": () => answer({ ...payload(), settings: store.saved }),
    "dreame_control/settings/set": (m: Record<string, unknown>) => answer((store.saved = { ...store.saved, ...(m.settings as object) })),
  };
  return { store, ws };
};

const mount = async (ws: Record<string, unknown>) => {
  const fake = fakeHass({ ws, states: [entity("todo.courses", "0", { friendly_name: "Liste de courses" })] });
  const el = document.createElement("dc-notifications-card") as Card;
  Object.assign(el, { hass: fake.hass, device: fakeDevice({}) });
  document.body.append(el);
  await settle(el);
  return { el, ...fake };
};
const root = (el: Card) => el.shadowRoot!;
const switchOf = (el: Card, label: string) => root(el).querySelector<HTMLButtonElement>(`button[role="switch"][aria-label="${label}"]`)!;
const selectOf = (el: Card, label: string) => root(el).querySelector<HTMLSelectElement>(`select[aria-label="${label}"]`)!;
const sent = (callWS: { mock: { calls: Array<[Record<string, unknown>]> } }) =>
  callWS.mock.calls.map(([m]) => m).filter((m) => m.type === "dreame_control/settings/set");

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
});

describe("notifications : affichage", () => {
  it("téléphones nommés sans « mobile_app_ », choix de l'utilisateur cochés, seuil inhabituel proposé", async () => {
    const { el, callWS } = await mount({ "dreame_control/settings/get": payload() });
    expect(callWS).toHaveBeenCalledWith({ type: "dreame_control/settings/get", entry_id: "e1" });
    expect(switchOf(el, "pixel 7").getAttribute("aria-checked")).toBe("true");
    expect(switchOf(el, "ipad salon").getAttribute("aria-checked")).toBe("false");
    expect(switchOf(el, fr("notify_error")).getAttribute("aria-checked")).toBe("false");
    // Liste « À faire » : nom de l'entité ; seuil 12 % (réglé ailleurs) ajouté aux choix, trié.
    expect([...selectOf(el, fr("todo_list")).options].map((o) => o.textContent)).toEqual([fr("todo_none"), "Liste de courses"]);
    expect([...selectOf(el, fr("wear_threshold")).options].map((o) => o.value)).toEqual(["5", "10", "12", "15", "20", "30"]);
    // Option marquée choisie (happy-dom calcule mal la valeur d'un menu rempli après coup).
    expect([...selectOf(el, fr("wear_threshold")).options].filter((o) => o.hasAttribute("selected")).map((o) => o.value)).toEqual(["12"]);
  });

  it("aucun téléphone : conseil d'installer l'application, pas d'options d'envoi", async () => {
    const { el } = await mount({ "dreame_control/settings/get": { ...payload({ notify_targets: [] }), notify_services: [] } });
    expect(root(el).textContent).toContain(fr("notify_none"));
    expect(switchOf(el, fr("notify_finished"))).toBeNull();
  });

  it("lecture refusée : l'erreur est dite (pas une carte vide)", async () => {
    const { el } = await mount({
      "dreame_control/settings/get": () => Promise.reject({ code: "offline", message: "hors ligne" }),
    });
    expect(root(el).querySelector('[role="status"].error')!.textContent).toBe(fr("error_offline"));
  });
});

describe("notifications : changements", () => {
  it("bascule : seul ce réglage est envoyé, la liste des robots n'est pas relue", async () => {
    const { el, callWS } = await mount(server().ws);
    const changed = vi.fn();
    document.body.addEventListener(DEVICES_CHANGED, changed);
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    expect(sent(callWS)).toEqual([{ type: "dreame_control/settings/set", entry_id: "e1", settings: { notify_error: true } }]);
    expect(switchOf(el, fr("notify_error")).getAttribute("aria-checked")).toBe("true");
    expect(changed).not.toHaveBeenCalled();
    document.body.removeEventListener(DEVICES_CHANGED, changed);
  });

  it("seuil d'usure changé : la liste des robots, qui le donne à toute la page, est relue une fois enregistré", async () => {
    const { store, ws } = server();
    const { el } = await mount(ws);
    const saved: unknown[] = [];
    const changed = () => saved.push(store.saved.consumable_threshold);
    document.body.addEventListener(DEVICES_CHANGED, changed);
    const threshold = selectOf(el, fr("wear_threshold"));
    threshold.value = "30";
    threshold.dispatchEvent(new Event("change"));
    expect(saved).toEqual([]);
    await settle(el);
    expect(saved).toEqual([30]);
    document.body.removeEventListener(DEVICES_CHANGED, changed);
  });

  it("réglages changés sur un autre écran : ni réactivés, ni perdus, et affichés", async () => {
    const { store, ws } = server();
    const { el } = await mount(ws);
    store.saved = settings({ notify_consumable: false, notify_targets: ["mobile_app_pixel_7", "mobile_app_tablette"] });
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    switchOf(el, "ipad salon").click();
    await settle(el);
    expect(store.saved).toEqual(
      settings({ notify_error: true, notify_consumable: false, notify_targets: ["mobile_app_pixel_7", "mobile_app_tablette", "mobile_app_ipad_salon"] }),
    );
    expect(switchOf(el, fr("notify_consumable")).getAttribute("aria-checked")).toBe("false");
  });

  it("téléphone ajouté sur un autre écran depuis l'ouverture : gardé quand on en change un ici", async () => {
    const { store, ws } = server();
    const { el } = await mount(ws);
    store.saved = settings({ notify_targets: ["mobile_app_pixel_7", "mobile_app_tablette"] });
    switchOf(el, "ipad salon").click();
    await settle(el, 12);
    expect(store.saved.notify_targets).toEqual(["mobile_app_pixel_7", "mobile_app_tablette", "mobile_app_ipad_salon"]);
  });

  it("deux téléphones changés coup sur coup : les deux choix sont gardés, et affichés tout de suite", async () => {
    const { store, ws } = server();
    const { el } = await mount(ws);
    switchOf(el, "ipad salon").click();
    switchOf(el, "pixel 7").click();
    await el.updateComplete;
    expect(["ipad salon", "pixel 7"].map((name) => switchOf(el, name).getAttribute("aria-checked"))).toEqual(["true", "false"]);
    await settle(el, 12);
    expect(store.saved.notify_targets).toEqual(["mobile_app_ipad_salon"]);
  });

  it("liaison coupée : l'interrupteur d'un téléphone revient, l'erreur est dite, rien n'est envoyé ; rétablie, il fonctionne", async () => {
    const { store, ws } = server();
    let down = false;
    const { el, callWS } = await mount({
      ...ws,
      "dreame_control/settings/get": () => (down ? Promise.reject(new Error("Connection lost")) : ws["dreame_control/settings/get"]()),
    });
    down = true;
    switchOf(el, "ipad salon").click();
    await settle(el, 12);
    expect(["ipad salon", "pixel 7"].map((name) => switchOf(el, name).getAttribute("aria-checked"))).toEqual(["false", "true"]);
    expect(root(el).querySelector('[role="status"].error')!.textContent).toBe("Connection lost");
    expect(sent(callWS)).toHaveLength(0);
    // Le même touché deux fois de suite : toujours ce qui est enregistré.
    switchOf(el, "ipad salon").click();
    await el.updateComplete;
    switchOf(el, "ipad salon").click();
    await settle(el, 12);
    expect(switchOf(el, "ipad salon").getAttribute("aria-checked")).toBe("false");
    down = false;
    switchOf(el, "ipad salon").click();
    await settle(el, 12);
    expect(store.saved.notify_targets).toEqual(["mobile_app_pixel_7", "mobile_app_ipad_salon"]);
    expect(root(el).querySelector('[role="status"].error')).toBeNull();
  });

  it("téléphone ajouté puis retiré de la liste d'envoi", async () => {
    const { el, callWS } = await mount(server().ws);
    switchOf(el, "ipad salon").click();
    await settle(el);
    switchOf(el, "pixel 7").click();
    await settle(el);
    expect(sent(callWS).map((m) => (m.settings as { notify_targets: string[] }).notify_targets)).toEqual([
      ["mobile_app_pixel_7", "mobile_app_ipad_salon"],
      ["mobile_app_ipad_salon"],
    ]);
  });

  it("dernier téléphone retiré : les types de notification disparaissent", async () => {
    const { el } = await mount(server().ws);
    switchOf(el, "pixel 7").click();
    await settle(el);
    expect(switchOf(el, fr("notify_finished"))).toBeNull();
  });

  it("liste « À faire » et seuil : valeur envoyée (aucune liste → null), valeur du serveur affichée", async () => {
    const { el, callWS } = await mount({
      "dreame_control/settings/get": payload({ todo_entity: "todo.courses" }),
      // Le serveur borne le seuil : sa valeur l'emporte sur celle demandée.
      "dreame_control/settings/set": (m: Record<string, unknown>) => ({ ...(m.settings as object), consumable_threshold: 20 }),
    });
    const todo = selectOf(el, fr("todo_list"));
    expect(todo.value).toBe("todo.courses");
    todo.value = "";
    todo.dispatchEvent(new Event("change"));
    await settle(el);
    expect((sent(callWS)[0].settings as { todo_entity: unknown }).todo_entity).toBeNull();
    const threshold = selectOf(el, fr("wear_threshold"));
    threshold.value = "30";
    threshold.dispatchEvent(new Event("change"));
    await settle(el);
    expect((sent(callWS)[1].settings as { consumable_threshold: unknown }).consumable_threshold).toBe(30);
    expect(selectOf(el, fr("wear_threshold")).value).toBe("20");
  });

  it("enregistrement refusé : erreur affichée, état relu au serveur", async () => {
    let reads = 0;
    const { el } = await mount({
      "dreame_control/settings/get": () => (++reads === 1 ? payload() : payload({ notify_finished: false })),
      "dreame_control/settings/set": () => Promise.reject({ code: "offline", message: "hors ligne" }),
    });
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    expect(reads).toBe(2);
    expect(root(el).querySelector('[role="status"].error')!.textContent).toBe(fr("error_offline"));
    // Affichage = ce que le serveur a vraiment : le choix refusé est annulé, l'autre changement repris.
    expect(switchOf(el, fr("notify_error")).getAttribute("aria-checked")).toBe("false");
    expect(switchOf(el, fr("notify_finished")).getAttribute("aria-checked")).toBe("false");
  });

  it("refus puis relecture impossible : retour à l'état d'avant", async () => {
    let reads = 0;
    const { el } = await mount({
      "dreame_control/settings/get": () => (++reads === 1 ? payload() : Promise.reject(new Error("coupé"))),
      "dreame_control/settings/set": () => Promise.reject(new Error("refusé")),
    });
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    expect(switchOf(el, fr("notify_error")).getAttribute("aria-checked")).toBe("false");
    expect(root(el).querySelector('[role="status"].error')!.textContent).toBe("refusé");
  });

  it("enregistrement réussi après un refus : l'erreur disparaît", async () => {
    let fail = true;
    const { el } = await mount({
      "dreame_control/settings/get": payload(),
      "dreame_control/settings/set": (m: Record<string, unknown>) => (fail ? Promise.reject(new Error("refusé")) : m.settings),
    });
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    expect(root(el).querySelector('[role="status"].error')).not.toBeNull();
    fail = false;
    switchOf(el, fr("notify_error")).click();
    await settle(el);
    expect(root(el).querySelector('[role="status"].error')).toBeNull();
  });
});
