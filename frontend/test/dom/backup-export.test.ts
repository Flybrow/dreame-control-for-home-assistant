// @vitest-environment happy-dom
// Carte « Sauvegarde » : export du fichier (contenu, nom, zones en biais confirmées, erreur
// affichée) et cas d'échec de l'import (fichier illisible, versions refusées, autre étage,
// programmations interrompues), import au clavier.

import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/backup-card";
import type { MapModel } from "../../src/map/model";
import { buildConfig, newSchedule } from "../../src/views/automations";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Card = HTMLElement & { updateComplete: Promise<boolean> };

const SNAPSHOT = { id: "s1", ts: 1700000000, map_id: 3, floor_key: true, reason: "edit", data: { walls: [], zones: [[0, 0, 1000, 1000]], no_mops: [] } };
const AUTOMATION = buildConfig({ ...newSchedule(), time: "10:00", name: "Matin" }, { vacuum: "vacuum.robot" }, "dreame_control_matin", "Robot");
const BACKUP = {
  format: "dreame-control-backup",
  version: 1,
  created: "2026-12-01T10:00:00.000Z",
  device: "Robot salon",
  entry_id: "e1",
  map_id: 3,
  restrictions: { walls: [[0, 0, 500, 0]], zones: [[0, 0, 1000, 1000]], no_mops: [] },
  history: [SNAPSHOT],
  automations: [AUTOMATION],
};
/** Condition ajoutée à une programmation dans l'éditeur de Home Assistant. */
const HOLIDAYS = { condition: "state", entity_id: "input_boolean.vacances", state: "off" };
/** Carte factice : un mur, une zone interdite (quadrilatère), pas de zone sans serpillière. */
const MODEL = {
  floorId: 3,
  angledZones: false,
  walls: [[0, 0, 500, 0, 7]],
  noGo: [
    [
      [100, 0],
      [300, 50],
      [250, 400],
      [0, 300],
    ],
  ],
  noMop: [],
} as unknown as MapModel;

const REGISTRIES = {
  "config/label_registry/list": [{ label_id: "dc", name: "Dreame Control" }],
  "config/category_registry/list": [{ category_id: "dc", name: "Dreame Control" }],
  "config/entity_registry/get": (m: Record<string, unknown>) => ({ entity_id: m.entity_id, platform: "automation", unique_id: "x", labels: ["dc"], categories: { automation: "dc" } }),
};

const mount = async (opts: { ws?: Record<string, unknown>; model?: MapModel; callApi?: (method: string, path: string) => Promise<unknown>; automation?: boolean } = {}) => {
  const automation = opts.automation === false ? [] : [entity("automation.matin", "on", { id: "dreame_control_matin", friendly_name: "Matin" })];
  const fake = fakeHass({
    states: [entity("vacuum.robot", "docked"), ...automation],
    ws: { "search/related": { automation: ["automation.matin"] }, "dreame_control/history/list": [SNAPSHOT], ...REGISTRIES, ...opts.ws },
    callApi: opts.callApi ?? (async (method: string) => (method === "GET" ? AUTOMATION : null)),
  });
  const el = document.createElement("dc-backup-card") as Card;
  Object.assign(el, {
    hass: fake.hass,
    device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }, { name: "Robot salon", robot_id: "rid", device_ids: ["d1"] }),
    model: opts.model,
  });
  document.body.append(el);
  await settle(el);
  return { el, ...fake };
};
const root = (el: Card) => el.shadowRoot!;
const message = (el: Card) => root(el).querySelector('[role="status"]');
const startsWith = (el: Card, start: string) => [...root(el).querySelectorAll<HTMLButtonElement>("button")].find((b) => b.textContent!.trim().startsWith(start));
const pick = async (el: Card, text: string) => {
  const input = root(el).querySelector<HTMLInputElement>("input[type=file]")!;
  Object.defineProperty(input, "files", { value: [new File([text], "sauvegarde.json", { type: "application/json" })], configurable: true });
  input.dispatchEvent(new Event("change"));
  await settle(el);
};

/** Fichiers « téléchargés » : contenu et nom. */
let downloads: Array<{ name: string; blob: Blob }>;
beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  downloads = [];
  let last: Blob | undefined;
  vi.spyOn(URL, "createObjectURL").mockImplementation((blob) => {
    last = blob as Blob;
    return "blob:sauvegarde";
  });
  vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => undefined);
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
    downloads.push({ name: this.download, blob: last! });
  });
});
afterEach(() => {
  document.body.innerHTML = "";
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("sauvegarde : export", () => {
  it("fichier : robot, étage, rectangles des zones, murs sans leur type, versions, programmations ; nom daté", async () => {
    const { el } = await mount({ model: MODEL });
    buttonText(root(el), fr("export"))!.click();
    await settle(el, 12);
    expect(downloads).toHaveLength(1);
    expect(downloads[0].name).toMatch(/^dreame-control-robot-salon-\d{4}-\d{2}-\d{2}\.json$/);
    const data = JSON.parse(await downloads[0].blob.text());
    expect(data).toMatchObject({
      format: "dreame-control-backup",
      version: 1,
      device: "Robot salon",
      robot_id: "rid",
      entry_id: "e1",
      map_id: 3,
      restrictions: { walls: [[0, 0, 500, 0]], zones: [[0, 0, 300, 400]], no_mops: [] },
      history: [SNAPSHOT],
    });
    expect(data.automations).toHaveLength(1);
    expect(data.automations[0].id).toBe("dreame_control_matin");
    expect(downloads[0].name.slice(-15, -5)).toBe(data.created.slice(0, 10));
    expect(message(el)!.textContent).toBe(fr("export_done", { count: 1 }));
  });

  it("programmation complétée dans Home Assistant : dans le fichier ; automatisation personnalisée : dite « non comprise »", async () => {
    const configs: Record<string, unknown> = {
      dreame_control_matin: { ...AUTOMATION, conditions: [HOLIDAYS] },
      perso: { id: "perso", alias: "Prévenir", triggers: [{ trigger: "state", entity_id: "vacuum.robot" }], conditions: [], actions: [{ action: "notify.notify" }] },
    };
    const { el, hass } = await mount({
      model: MODEL,
      ws: { "search/related": { automation: ["automation.matin", "automation.perso"] } },
      callApi: async (_method: string, path: string) => configs[path.split("/").pop()!],
    });
    hass.states["automation.perso"] = entity("automation.perso", "on", { id: "perso", friendly_name: "Prévenir" });
    buttonText(root(el), fr("export"))!.click();
    await settle(el, 12);
    const data = JSON.parse(await downloads[0].blob.text());
    expect(data.automations).toEqual([configs.dreame_control_matin]);
    expect(message(el)!.textContent).toBe(`${fr("export_done", { count: 1 })} ${fr("export_left_out", { count: 1 })}`);
  });

  it("automatisation illisible sur le moment : aucun fichier (il serait incomplet sans le dire), elle est nommée ; réessayer suffit", async () => {
    let busy = true;
    const { el } = await mount({ model: MODEL, callApi: async () => (busy ? Promise.reject({ status_code: 503, body: null }) : AUTOMATION) });
    buttonText(root(el), fr("export"))!.click();
    await settle(el, 12);
    expect(downloads).toHaveLength(0);
    expect(message(el)!.textContent).toBe(fr("error_prefix", { error: fr("backup_unread", { names: "Matin" }) }));
    expect(message(el)!.classList.contains("error")).toBe(true);
    busy = false;
    buttonText(root(el), fr("export"))!.click();
    await settle(el, 12);
    expect(downloads).toHaveLength(1);
    expect(message(el)!.textContent).toBe(fr("export_done", { count: 1 }));
  });

  it("carte pas encore reçue : fichier sans zones ni étage, et c'est dit", async () => {
    const { el } = await mount();
    buttonText(root(el), fr("export"))!.click();
    await settle(el, 12);
    const data = JSON.parse(await downloads[0].blob.text());
    expect(data.restrictions).toBeNull();
    expect(data.map_id).toBeNull();
    expect(message(el)!.textContent).toBe(`${fr("export_done", { count: 1 })} ${fr("export_no_map")}`);
  });

  it("zones en biais : confirmation ; refusée → aucun fichier", async () => {
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    const { el, callWS } = await mount({ model: { ...MODEL, angledZones: true } as unknown as MapModel });
    buttonText(root(el), fr("export"))!.click();
    await settle(el);
    expect(confirm).toHaveBeenCalledWith(fr("export_angled_confirm"));
    expect(downloads).toHaveLength(0);
    expect(callWS.mock.calls.map(([m]) => m.type)).not.toContain("dreame_control/history/list");
  });

  it("lecture des versions refusée : erreur affichée, bouton de nouveau utilisable", async () => {
    const { el } = await mount({ ws: { "dreame_control/history/list": () => Promise.reject({ code: "offline", message: "x" }) } });
    const exportButton = buttonText(root(el), fr("export"))!;
    exportButton.click();
    await settle(el, 12);
    expect(downloads).toHaveLength(0);
    expect(message(el)!.textContent).toBe(fr("error_prefix", { error: fr("error_offline") }));
    expect(message(el)!.classList.contains("error")).toBe(true);
    expect(exportButton.disabled).toBe(false);
  });
});

describe("sauvegarde : import, échecs", () => {
  it("fichier qui n'est pas du JSON : erreur, rien à restaurer", async () => {
    const { el } = await mount();
    await pick(el, "pas du json {");
    expect(message(el)!.classList.contains("error")).toBe(true);
    expect(startsWith(el, "Restaurer")).toBeUndefined();
  });

  it("zones restaurées mais versions refusées (non confirmé par le robot) : les deux sont dits", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el } = await mount({
      ws: {
        "dreame_control/restrictions/save": { confirmed: false },
        "dreame_control/history/import": () => Promise.reject({ code: "busy", message: "occupé" }),
      },
    });
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les zones")!.click();
    await settle(el);
    expect(message(el)!.textContent).toBe(`${fr("import_versions_failed", { error: fr("error_busy") })} ${fr("saved_unconfirmed")}`);
    expect(message(el)!.classList.contains("error")).toBe(true);
  });

  it("zones d'un autre étage refusées par le serveur : « autre étage », pas « la carte a changé »", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el } = await mount({ ws: { "dreame_control/restrictions/save": () => Promise.reject({ code: "other_map", message: "x" }) } });
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les zones")!.click();
    await settle(el);
    expect(message(el)!.textContent).toBe(fr("error_prefix", { error: fr("error_other_floor") }));
  });

  it("ancienne sauvegarde sans carte : confirmation supplémentaire ; refusée → rien envoyé", async () => {
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    const { el, callWS } = await mount();
    await pick(el, JSON.stringify({ ...BACKUP, map_id: undefined }));
    startsWith(el, "Restaurer les zones")!.click();
    await settle(el);
    expect(confirm.mock.calls).toEqual([[fr("import_zones_no_map")]]);
    expect(callWS.mock.calls.map(([m]) => m.type)).not.toContain("dreame_control/restrictions/save");
  });

  it("sans versions dans le fichier : « Restauré. », aucun import de versions", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, callWS } = await mount({ ws: { "dreame_control/restrictions/save": { confirmed: true } } });
    await pick(el, JSON.stringify({ ...BACKUP, history: [] }));
    startsWith(el, "Restaurer les zones")!.click();
    await settle(el);
    expect(message(el)!.textContent).toBe(fr("import_done"));
    expect(callWS.mock.calls.map(([m]) => m.type)).not.toContain("dreame_control/history/import");
  });

  it("programmations : écriture refusée → import arrêté, nombre fait / total et raison", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el } = await mount({
      automation: false,
      ws: { "search/related": {} },
      callApi: async (method: string) => {
        if (method === "POST") throw { message: "écriture refusée" };
        return null;
      },
    });
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les programmations")!.click();
    await settle(el, 12);
    expect(message(el)!.textContent).toBe(fr("import_partial", { done: 0, total: 1, error: "écriture refusée" }));
  });

  it("programmation existante illisible sur le moment : import arrêté avec sa raison (pas « modifiée dans Home Assistant »)", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, callApi } = await mount({ callApi: async () => Promise.reject({ status_code: 503, body: null }) });
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les programmations")!.click();
    await settle(el, 12);
    expect(callApi.mock.calls.some(([method]) => method === "POST")).toBe(false);
    expect(message(el)!.textContent).toBe(fr("import_partial", { done: 0, total: 1, error: fr("backup_unread", { names: "Matin" }) }));
  });

  it("programmation existante du même robot : mise à jour sous son identifiant, pas de doublon", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, callApi } = await mount();
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les programmations")!.click();
    await settle(el, 12);
    const posts = callApi.mock.calls.filter(([method]) => method === "POST");
    expect(posts.map(([, path]) => path)).toEqual(["config/automation/config/dreame_control_matin"]);
    expect(message(el)!.textContent).toBe(fr("import_done"));
  });

  it("programmation complétée dans Home Assistant : ajouts gardés si elle existe encore ; recréée sans eux, et dit", async () => {
    vi.stubGlobal("confirm", () => true);
    const completed = { ...AUTOMATION, conditions: [HOLIDAYS] };
    const restore = async (opts: Parameters<typeof mount>[0]) => {
      const { el, callApi, hass } = await mount(opts);
      callApi.mockImplementation(async (method: string, _path: string, data?: Record<string, unknown>) => {
        if (method === "GET") {
          if (opts?.automation === false) throw { status_code: 404 };
          return completed;
        }
        hass.states["automation.matin"] = entity("automation.matin", "on", { id: data!.id, friendly_name: "Matin" });
        return null;
      });
      await pick(el, JSON.stringify({ ...BACKUP, automations: [completed] }));
      startsWith(el, "Restaurer les programmations (1)")!.click();
      await settle(el, 12);
      const post = callApi.mock.calls.find(([method]) => method === "POST")! as unknown[];
      return { conditions: (post[2] as { conditions: unknown[] }).conditions, text: message(el)!.textContent };
    };
    expect(await restore({})).toEqual({ conditions: [HOLIDAYS], text: fr("import_done") });
    document.body.innerHTML = "";
    // Supprimée de HA : le contenu du fichier n'est jamais recopié tel quel.
    expect(await restore({ automation: false, ws: { "search/related": {} } })).toEqual({
      conditions: [],
      text: `${fr("import_done")} ${fr("import_incomplete", { count: 1 })}`,
    });
  });

  it("fichier d'un inconnu avec un modèle caché dans un réglage : compté comme illisible, rien à restaurer", async () => {
    const targets = { vacuum: "vacuum.robot", selects: { cleaning_mode: "select.x" } };
    const bomb = buildConfig({ ...newSchedule(), name: "Nettoyage du matin", settings: { cleaning_mode: "{% for a in range(99999) %}{% endfor %}" } }, targets, "dreame_control_a", "Robot");
    const { el } = await mount();
    await pick(el, JSON.stringify({ ...BACKUP, robot_id: "autre", automations: [bomb] }));
    expect(root(el).textContent).toContain(fr("import_skipped", { count: 1 }));
    expect(startsWith(el, "Restaurer les programmations")).toBeUndefined();
  });

  it("aspiration indisponible au moment de l'import : la puissance du fichier et celle de HA sont gardées", async () => {
    vi.stubGlobal("confirm", () => true);
    const targets = { vacuum: "vacuum.robot", suction: "select.robot_suction_level" };
    const turbo = buildConfig({ ...newSchedule(), time: "10:00", name: "Matin", suction: "turbo" }, targets, "dreame_control_matin", "Robot");
    const { el, hass, callApi } = await mount({ callApi: async (method: string) => (method === "GET" ? turbo : null) });
    // Liste indisponible telle que le robot la publie (réglages par pièce ou CleanGenius actifs).
    hass.states["select.robot_suction_level"] = entity("select.robot_suction_level", "unavailable", { options: ["unavailable"] });
    (el as unknown as { device: unknown }).device = fakeDevice(
      { vacuum: { vacuum: "vacuum.robot" }, select: { suction_level: "select.robot_suction_level" } },
      { name: "Robot salon", robot_id: "rid", device_ids: ["d1"] },
    );
    await pick(el, JSON.stringify({ ...BACKUP, automations: [turbo] }));
    startsWith(el, "Restaurer les programmations")!.click();
    await settle(el, 12);
    const post = callApi.mock.calls.find(([method]) => method === "POST")! as unknown[];
    expect((post[2] as { actions: unknown[] }).actions).toContainEqual(expect.objectContaining({ alias: "dc:suction", data: { option: "turbo" } }));
  });

  it("même identifiant qu'une automatisation hors de ce robot : jamais écrasée, comptée comme ignorée", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, callApi } = await mount({ ws: { "search/related": {} } });
    await pick(el, JSON.stringify(BACKUP));
    startsWith(el, "Restaurer les programmations")!.click();
    await settle(el, 12);
    expect(callApi.mock.calls.filter(([method]) => method === "POST")).toEqual([]);
    expect(message(el)!.textContent).toBe(fr("import_done_skipped", { count: 1 }));
  });

  it("« Importer » au clavier (Entrée, Espace) : ouvre le choix du fichier ; autre touche : rien", async () => {
    const { el } = await mount();
    const label = root(el).querySelector<HTMLElement>('label[role="button"]')!;
    const input = label.querySelector("input")!;
    const click = vi.spyOn(input, "click").mockImplementation(() => undefined);
    for (const key of ["Enter", " ", "a"]) label.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
    expect(click).toHaveBeenCalledTimes(2);
  });
});
