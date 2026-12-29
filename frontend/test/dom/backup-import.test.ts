// @vitest-environment happy-dom
// Import d'une sauvegarde (fichier JSON « dreame-control-backup ») : rien n'est écrit tant que
// l'utilisateur n'a pas confirmé ; confirmé, un seul envoi vers le bon robot. Une automatisation
// changée dans Home Assistant pendant l'import garde ses ajouts.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/backup-card";
import type { DeviceInfo } from "../../src/api";
import type { HomeAssistant } from "../../src/ha-types";
import { buildConfig, newSchedule } from "../../src/views/automations";
import { settle } from "./helpers";

type Card = HTMLElement & { updateComplete: Promise<boolean> };

const SNAPSHOT = { id: "s1", ts: 1700000000, map_id: 3, floor_key: true, reason: "edit", data: { walls: [], zones: [[0, 0, 1000, 1000]], no_mops: [] } };
/** Nettoyage complet à 10:00, tel qu'enregistré par l'éditeur simple. */
const AUTOMATION = buildConfig({ ...newSchedule(), time: "10:00", name: "Matin" }, { vacuum: "vacuum.robot" }, "dreame_control_matin", "Robot");
const BACKUP = {
  format: "dreame-control-backup",
  version: 1,
  created: "2026-12-01T10:00:00.000Z",
  device: "Robot",
  entry_id: "e1",
  map_id: 3,
  restrictions: { walls: [[0, 0, 500, 0]], zones: [[0, 0, 1000, 1000]], no_mops: [] },
  history: [SNAPSHOT],
  automations: [AUTOMATION],
};

type Config = Record<string, any>;
interface Options {
  /** Automatisations du fichier de l'éditeur de HA, par identifiant. */
  files?: Record<string, Config>;
  /** Celles liées au robot (dans sa liste) ; par défaut, toutes. */
  listed?: string[];
  /** Après chaque écriture : ce que l'utilisateur change au même moment dans HA. */
  onWrite?: (files: Record<string, Config>) => void;
  /** Lecture du fichier refusée par HA (occupé). */
  busy?: boolean;
}

const mount = async ({ files = {}, listed = Object.keys(files), onWrite, busy }: Options = {}) => {
  const ws: Array<Record<string, unknown>> = [];
  const api: Array<[string, string, unknown]> = [];
  const hass = {
    user: { is_admin: true },
    language: "fr",
    locale: { language: "fr" },
    states: {
      "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes: {} },
      ...Object.fromEntries(listed.map((id) => [`automation.${id}`, { entity_id: `automation.${id}`, state: "on", attributes: { id } }])),
    } as Record<string, unknown>,
    callWS: async (msg: Record<string, unknown>) => {
      ws.push(msg);
      switch (msg.type) {
        case "search/related":
          return { automation: listed.map((id) => `automation.${id}`) };
        case "automation/config":
          return { config: structuredClone(files[String(msg.entity_id).slice("automation.".length)]) };
        case "dreame_control/restrictions/save":
          return { confirmed: true };
        case "dreame_control/history/import":
          return { added: 1 };
        case "config/label_registry/list":
          return [{ label_id: "dc", name: "Dreame Control" }];
        case "config/category_registry/list":
          return [{ category_id: "dc", name: "Dreame Control" }];
        case "config/entity_registry/get":
          return { entity_id: msg.entity_id, platform: "automation", unique_id: "x", labels: ["dc"], categories: { automation: "dc" } };
        default:
          return null;
      }
    },
    callApi: async (method: string, path: string, body?: Record<string, unknown>) => {
      api.push([method, path, body]);
      if (method === "GET") {
        if (busy) throw { status_code: 500, body: { message: "occupé" } };
        const file = files[path.split("/").pop()!];
        if (!file) throw { status_code: 404 };
        return structuredClone(file);
      }
      // Automatisation enregistrée : HA crée son entité.
      hass.states[`automation.${String(body!.id)}`] = { entity_id: `automation.${String(body!.id)}`, state: "on", attributes: { id: body!.id } };
      files[String(body!.id)] = body!;
      onWrite?.(files);
      return null;
    },
  };
  const device = { entry_id: "e1", name: "Robot", device_ids: ["d1"], entities: { vacuum: { vacuum: "vacuum.robot" } } } as unknown as DeviceInfo;
  const el = document.createElement("dc-backup-card") as Card;
  Object.assign(el, { hass: hass as unknown as HomeAssistant, device });
  document.body.append(el);
  await settle(el);
  return { el, ws, api };
};

/** Fichier choisi dans le sélecteur « Importer ». */
const pick = async (el: Card, content: unknown) => {
  const input = el.shadowRoot!.querySelector<HTMLInputElement>("input[type=file]")!;
  const file = new File([JSON.stringify(content)], "sauvegarde.json", { type: "application/json" });
  Object.defineProperty(input, "files", { value: [file], configurable: true });
  input.dispatchEvent(new Event("change"));
  await settle(el);
};
const button = (el: Card, start: string) => [...el.shadowRoot!.querySelectorAll<HTMLButtonElement>("button")].find((b) => b.textContent!.trim().startsWith(start));
const writes = (ws: Array<Record<string, unknown>>) => ws.filter((m) => String(m.type).startsWith("dreame_control/"));

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
  vi.unstubAllGlobals();
});

describe("import d'une sauvegarde : zones, murs et versions", () => {
  it("confirmation refusée : ni zones envoyées, ni versions importées", async () => {
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    const { el, ws, api } = await mount();
    await pick(el, BACKUP);
    button(el, "Restaurer les zones et murs (2)")!.click();
    await settle(el);
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(writes(ws)).toEqual([]);
    expect(api).toEqual([]);
  });

  it("confirmée : zones envoyées au robot, puis un seul import des versions, pour ce robot", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, ws } = await mount();
    await pick(el, BACKUP);
    button(el, "Restaurer les zones et murs")!.click();
    await settle(el);
    expect(writes(ws).map((m) => m.type)).toEqual(["dreame_control/restrictions/save", "dreame_control/history/import"]);
    expect(writes(ws)[0]).toEqual({ type: "dreame_control/restrictions/save", entry_id: "e1", ...BACKUP.restrictions, map_id: 3 });
    expect(writes(ws)[1]).toEqual({ type: "dreame_control/history/import", entry_id: "e1", snapshots: [SNAPSHOT] });
    expect(el.shadowRoot!.textContent).toContain("Importé, avec 1 version(s) sauvegardée(s)");
  });

  it.each([
    ["fichier qui n'est pas une sauvegarde", { format: "autre", version: 1, automations: [] }],
    ["sauvegarde d'une version inconnue (interface plus récente)", { ...BACKUP, version: 2 }],
  ])("%s : erreur, aucun bouton de restauration", async (_what, content) => {
    const { el, ws } = await mount();
    await pick(el, content);
    expect(el.shadowRoot!.querySelector(".message.error")!.textContent).toContain("Ce fichier n'est pas une sauvegarde Dreame Control");
    expect(button(el, "Restaurer les zones")).toBeUndefined();
    expect(writes(ws)).toEqual([]);
  });
});

describe("import d'une sauvegarde : programmations", () => {
  it("confirmation refusée : aucune automatisation écrite", async () => {
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    const { el, api } = await mount();
    await pick(el, BACKUP);
    button(el, "Restaurer les programmations (1)")!.click();
    await settle(el);
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(api.filter(([method]) => method !== "GET")).toEqual([]);
  });

  it("confirmée : une seule automatisation écrite, sous l'identifiant du fichier (même robot)", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, api } = await mount();
    await pick(el, BACKUP);
    button(el, "Restaurer les programmations (1)")!.click();
    await settle(el, 12);
    const posts = api.filter(([method]) => method === "POST");
    expect(posts).toHaveLength(1);
    expect(posts[0][1]).toBe("config/automation/config/dreame_control_matin");
    expect((posts[0][2] as Record<string, unknown>).id).toBe("dreame_control_matin");
    expect(el.shadowRoot!.textContent).toContain("Restauré.");
  });

  describe("automatisations changées dans Home Assistant pendant l'import", () => {
    const schedule = (time: string, id: string) => buildConfig({ ...newSchedule(), time, name: id }, { vacuum: "vacuum.robot" }, id, "Robot");
    const MORNING = schedule("08:00", "dreame_control_matin");
    const EVENING = schedule("18:00", "dreame_control_soir");
    const HOLIDAYS = { condition: "state", entity_id: "input_boolean.vacances", state: "off" };
    /** Même programmation, complétée dans l'éditeur de HA. */
    const completed = (config: Config) => ({ ...config, conditions: [...config.conditions, HOLIDAYS] });
    const restore = async (opts: Options) => {
      vi.stubGlobal("confirm", () => true);
      const mounted = await mount(opts);
      await pick(mounted.el, { ...BACKUP, automations: [MORNING, EVENING] });
      button(mounted.el, "Restaurer les programmations (2)")!.click();
      await settle(mounted.el, 20);
      const written = Object.fromEntries(mounted.api.filter(([method]) => method === "POST").map(([, , body]) => [(body as Config).id, body as Config]));
      return { written, text: mounted.el.shadowRoot!.textContent! };
    };

    it("complétée après la lecture de la liste : l'ajout est gardé", async () => {
      const { written } = await restore({
        files: { dreame_control_matin: MORNING, dreame_control_soir: EVENING },
        onWrite: (files) => (files.dreame_control_soir = completed(EVENING)),
      });
      expect(Object.keys(written)).toEqual(["dreame_control_matin", "dreame_control_soir"]);
      expect(written.dreame_control_soir.conditions).toContainEqual(HOLIDAYS);
    });

    it("devenue une autre automatisation (« avancée ») après la lecture de la liste : pas touchée, et comptée", async () => {
      const { written, text } = await restore({
        files: { dreame_control_matin: MORNING, dreame_control_soir: EVENING },
        onWrite: (files) => (files.dreame_control_soir = { id: "dreame_control_soir", alias: "Lumières", triggers: [], actions: [{ action: "light.turn_on" }] }),
      });
      expect(Object.keys(written)).toEqual(["dreame_control_matin"]);
      expect(text).toContain("Importé. 1 programmation(s) ignorée(s)");
    });

    it("absente de la liste du robot (entité désactivée) mais encore dans le fichier de HA : complétée, elle garde ses ajouts", async () => {
      const { written } = await restore({ files: { dreame_control_matin: completed(MORNING) }, listed: [] });
      expect(Object.keys(written)).toEqual(["dreame_control_matin", "dreame_control_soir"]);
      expect(written.dreame_control_matin.conditions).toContainEqual(HOLIDAYS);
      expect(written.dreame_control_soir).toEqual(EVENING);
    });

    it("fichier de HA illisible sur le moment : import arrêté, rien n'est écrasé", async () => {
      const { written, text } = await restore({ files: { dreame_control_matin: MORNING, dreame_control_soir: EVENING }, busy: true });
      expect(written).toEqual({});
      expect(text).toContain("Import arrêté après 0 programmation(s) sur 2");
    });
  });
});
