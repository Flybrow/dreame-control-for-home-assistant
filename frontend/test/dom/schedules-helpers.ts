// Outils des tests du Planning (<dc-schedules-section>) : programmations d'essai, faux Home Assistant
// (fichier des automatisations, registres), gestes dans la section.

import { expect, vi } from "vitest";
import type { DeviceInfo } from "../../src/api";
import type { HomeAssistant } from "../../src/ha-types";
import type { MapTapDetail } from "../../src/map/map-view";
import type { Shape } from "../../src/map/shapes";
import { buildConfig, newSchedule, type SimpleSchedule } from "../../src/views/automations";
import "../../src/views/schedules-section";
import type { MapState } from "../../src/views/section";
import { fr } from "./fake-hass";
import { settle } from "./helpers";

export interface Section extends HTMLElement {
  hass: HomeAssistant;
  device: DeviceInfo;
  model: unknown;
  mapView: unknown;
  localFloor: unknown;
  shadowRoot: ShadowRoot;
  updateComplete: Promise<boolean>;
  mapState(): MapState;
  isDirty(): boolean;
  onMapTap(detail: MapTapDetail): void;
  onShapeChange(shape: Shape): void;
  onShapeDelete(shape: Shape): void;
  _draft?: { schedule: SimpleSchedule };
}

interface Auto {
  entity: string;
  id: string;
  name: string;
  on?: boolean;
  config: Record<string, unknown>;
}

/** Programmation simple enregistrée par l'éditeur (fichier de l'éditeur de HA). */
export const simple = (entity: string, id: string, name: string, patch: Partial<SimpleSchedule> = {}, on = true): Auto => ({
  entity,
  id,
  name,
  on,
  // Passée par JSON, comme HA la garde : la copie d'une condition n'est pas la condition elle-même.
  config: JSON.parse(JSON.stringify(buildConfig({ ...newSchedule(), name, ...patch }, { vacuum: "vacuum.robot" }, id, "Robot"))),
});

/** Automatisation que l'éditeur simple ne sait pas lire (modifiable dans HA seulement). */
export const advanced = (): Auto => ({
  entity: "automation.avancee",
  id: "avancee",
  name: "Avancée",
  config: { id: "avancee", alias: "Avancée", triggers: [{ trigger: "sun", event: "sunset" }], conditions: [], actions: [{ action: "script.turn_on" }] },
});

// Carte en direct (17) numérotée autrement que son étage enregistré (3) : cas normal d'un robot.
export const MODEL = {
  floorId: 3,
  mapId: 17,
  rooms: [
    { id: 1, name: "Cuisine", order: 0, x: 100, y: 200, hidden: false },
    { id: 2, name: "Salon", order: 1, x: 300, y: 400, hidden: false },
  ],
};

interface Options {
  autos?: Auto[];
  admin?: boolean;
  selectedMap?: number | null;
  suctions?: string[];
  related?: () => Promise<unknown>;
  /** Rangement (étiquette) refusé par HA après l'enregistrement. */
  organiseFails?: boolean;
  noVacuum?: boolean;
}

export const setup = async (opts: Options = {}) => {
  const autos = opts.autos ?? [];
  const configs = new Map(autos.map((a) => [a.id, a.config]));
  const states: Record<string, unknown> = {
    "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes: { selected_map_id: opts.selectedMap === undefined ? 3 : opts.selectedMap, maps: [{ id: 3 }, { id: 4 }] } },
    "select.robot_suction_level": { entity_id: "select.robot_suction_level", state: "standard", attributes: { options: opts.suctions ?? [] } },
  };
  for (const a of autos) states[a.entity] = { entity_id: a.entity, state: a.on === false ? "off" : "on", attributes: { id: a.id, friendly_name: a.name } };
  const posted: Array<Record<string, any>> = [];
  const callApi = vi.fn(async (method: string, path: string, data?: Record<string, unknown>) => {
    const id = decodeURIComponent(path.split("/").pop()!);
    if (method === "GET") {
      if (configs.has(id)) return structuredClone(configs.get(id));
      // Réponse de Home Assistant pour une automatisation absente du fichier de l'éditeur.
      throw { error: "Response error: 404", status_code: 404, body: { message: "Resource not found" } };
    }
    if (method === "POST") {
      posted.push(data!);
      configs.set(id, data!);
      states[`automation.${id}`] = { entity_id: `automation.${id}`, state: "on", attributes: { id } };
    }
    return {};
  });
  const callWS = vi.fn(async (msg: Record<string, unknown>) => {
    switch (msg.type) {
      case "search/related":
        return opts.related ? opts.related() : { automation: autos.map((a) => a.entity) };
      case "dreame_control/schedules/list":
        return { automations: autos.map((a) => ({ entity_id: a.entity, id: a.id, name: a.name, config: a.config })) };
      case "config/label_registry/list":
        if (opts.organiseFails) throw new Error("étiquettes indisponibles");
        return [{ label_id: "l", name: "Dreame Control" }];
      case "config/category_registry/list":
        return [{ category_id: "c", name: "Dreame Control" }];
      case "config/entity_registry/get":
        return { entity_id: msg.entity_id, platform: "automation", unique_id: "x", labels: ["l"], categories: { automation: "c" } };
      default:
        return null;
    }
  });
  const callService = vi.fn(async (..._args: unknown[]) => undefined);
  const hass = {
    user: { is_admin: opts.admin ?? true },
    language: "fr",
    locale: { language: "fr" },
    states,
    callApi,
    callWS,
    callService,
    formatEntityState: (_obj: unknown, s: string) => s,
  } as unknown as HomeAssistant;
  const device = {
    entry_id: "e1",
    name: "Robot",
    device_ids: ["d1"],
    entities: { ...(opts.noVacuum ? {} : { vacuum: { vacuum: "vacuum.robot" } }), select: { suction_level: "select.robot_suction_level" } },
  } as unknown as DeviceInfo;
  const el = document.createElement("dc-schedules-section") as Section;
  Object.assign(el, { hass, device, model: MODEL });
  document.body.append(el);
  await settle(el);
  return { el, callApi, callWS, callService, posted, configs };
};

export const buttons = (el: Section) => [...el.shadowRoot.querySelectorAll<HTMLButtonElement>("button")];
export const byText = (el: Section, text: string) => buttons(el).find((b) => b.textContent!.trim() === text);
export const byLabel = (el: Section, label: string) => el.shadowRoot.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`);
export const itemLabel = (key: "run_now" | "edit" | "open_in_ha", name: string) => fr("label_value", { label: fr(key), value: name });
export const click = async (el: Section, b: HTMLButtonElement | null | undefined) => {
  expect(b).toBeTruthy();
  b!.click();
  await settle(el);
};
export const openList = (el: Section) => click(el, el.shadowRoot.querySelector<HTMLButtonElement>("button.fold"));
export const message = (el: Section) => el.shadowRoot.querySelector("[role=status]")?.textContent?.trim();
export const newDraft = async (el: Section) => {
  await openList(el);
  await click(el, byText(el, fr("new_schedule")));
};
export const save = (el: Section) => click(el, byText(el, fr("save")));
export const clean = (config: Record<string, any>) => (config.actions as Array<Record<string, any>>).find((a) => String(a.alias).startsWith("dc:clean"))!;
