// Éditeur de carte dans un DOM (happy-dom) : montage et gestes communs à ses tests.

import "../../src/views/editor-section";
import type { DcEditorSection } from "../../src/views/editor-section";
import type { DeviceInfo } from "../../src/api";
import type { MapModel } from "../../src/map/model";
import type { DcMapView } from "../../src/map/map-view";
import type { HomeAssistant } from "../../src/ha-types";
import { settle } from "./helpers";

export const baseModel = (floorId = 3, extra: Record<string, unknown> = {}) =>
  ({
    floorId,
    rooms: [],
    noGo: [],
    noMop: [],
    walls: [],
    furnitures: [],
    toScreen: (x: number, y: number) => [x / 50, y / 50],
    roomAt: () => 5,
    ...extra,
  }) as unknown as MapModel;

interface SetupOptions {
  admin?: boolean;
  model?: MapModel;
  vacuumAttrs?: Record<string, unknown>;
  ws?: (msg: Record<string, any>) => unknown;
  mapView?: boolean;
}

export const setup = async (opts: SetupOptions = {}) => {
  const sent: Record<string, any>[] = [];
  const hass = {
    user: { is_admin: opts.admin ?? true },
    language: "fr",
    locale: { language: "fr" },
    states: { "vacuum.robot": { entity_id: "vacuum.robot", state: "docked", attributes: { selected_map_id: 3, ...(opts.vacuumAttrs ?? {}) } } },
    callWS: async (msg: Record<string, any>) => {
      sent.push(msg);
      return opts.ws ? opts.ws(msg) : null;
    },
    callService: async () => undefined,
  } as unknown as HomeAssistant;
  const device = { entry_id: "e1", name: "Robot", model: null, firmware: null, entities: { vacuum: { vacuum: "vacuum.robot" } } } as DeviceInfo;
  const el = document.createElement("dc-editor-section") as DcEditorSection;
  // Carte : seul le centre de la vue sert ici (là où une forme est ajoutée).
  const mapView = opts.mapView === false ? undefined : ({ centerMm: () => [5000, 5000] } as unknown as DcMapView);
  Object.assign(el, { hass, device, model: opts.model ?? baseModel(), mapView });
  document.body.append(el);
  await el.updateComplete;
  return { el, sent };
};

export const root = (el: DcEditorSection) => el.shadowRoot!;
export const button = (el: DcEditorSection, text: string) =>
  [...root(el).querySelectorAll<HTMLButtonElement>(".fold-body.open button")].find((b) => b.textContent!.trim() === text);
export const tool = async (el: DcEditorSection, label: string) => {
  [...root(el).querySelectorAll<HTMLButtonElement>(".fold-body.open .segmented button")].find((b) => b.textContent!.trim() === label)!.click();
  await el.updateComplete;
};
export const tools = (el: DcEditorSection) => [...root(el).querySelectorAll<HTMLButtonElement>(".fold-body.open .segmented button")].map((b) => b.textContent!.trim());
/** Bouton « + … » d'ajout (le libellé peut être aussi celui d'un outil : « Tapis »). */
export const add = async (el: DcEditorSection, label: string) => {
  [...root(el).querySelectorAll<HTMLButtonElement>(".fold-body.open button.btn.outline")].find((b) => b.textContent!.trim() === label)!.click();
  await el.updateComplete;
};
export const saveButton = (el: DcEditorSection) => root(el).querySelector<HTMLButtonElement>(".fold-body.open button.btn.primary.big")!;
export const save = async (el: DcEditorSection) => {
  saveButton(el).click();
  await settle(el);
};
export const count = (el: DcEditorSection) => root(el).querySelector(".fold-body.open .actions .hint")?.textContent!.trim();
export const message = (el: DcEditorSection) => root(el).querySelector("[role=status].message");
export const ofType = (sent: Record<string, any>[], type: string) => sent.filter((m) => m.type === `dreame_control/${type}`);
