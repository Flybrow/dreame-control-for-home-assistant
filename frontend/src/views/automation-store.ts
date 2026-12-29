// Programmations : accès à Home Assistant (liste, lecture, enregistrement, rangement).

import { entityRegistry, errorCode, errorText, isAdmin, type DeviceInfo } from "../api";
import type { HomeAssistant } from "../ha-types";
import { isSafeId, LABEL_NAME, OWN_ID, type RobotAutomation, type SimpleSchedule } from "./automation-model";
import { parseConfig, parseEditable } from "./automation-parse";

// --- Accès à Home Assistant -----------------------------------------------------

const sortAutomations = (list: RobotAutomation[]) =>
  list.sort((a, b) => sortTime(a.simple ?? a.editable?.schedule).localeCompare(sortTime(b.simple ?? b.editable?.schedule)) || a.name.localeCompare(b.name));

/** Heure de tri : la première heure fixe ; sans heure (autres déclencheurs) après les autres. */
const sortTime = (s?: SimpleSchedule) => (s?.timeEnabled ? [s.time, ...s.extraTimes].sort()[0] : "99");

type Config = Record<string, any>;

/** Lecture d'une configuration : `unread` si elle est illisible sur le moment ; ni l'un ni l'autre si elle n'existe plus. */
type Reading = Pick<RobotAutomation, "config" | "unread">;

/** Identifiant et nom d'une automatisation, d'après son entité et sa configuration. */
const refOf = (hass: HomeAssistant, entityId: string, reading: Reading): Pick<RobotAutomation, "id" | "name"> & Reading => {
  const attributes = hass.states[entityId]?.attributes;
  const { config } = reading;
  return { id: config?.id ?? attributes?.id, name: attributes?.friendly_name ?? config?.alias ?? entityId, ...reading };
};

/** Configuration chargée par l'entité (gardée en mémoire par HA : aucun fichier lu). */
const loadedConfig = (hass: HomeAssistant, entityId: string): Promise<Reading> =>
  hass
    .callWS<{ config: Config }>({ type: "automation/config", entity_id: entityId })
    .then(({ config }): Reading => ({ config }))
    .catch((err): Reading => (errorCode(err) === "not_found" ? {} : { unread: true }));

/** Toutes les automatisations liées au robot (appareils Dreame Control et Dreame Vacuum). */
export const listRobotAutomations = async (hass: HomeAssistant, device: DeviceInfo): Promise<RobotAutomation[]> => {
  // Configuration des automatisations : réservée aux administrateurs, comme dans HA (le
  // prochain départ est publié pour tous par le capteur « Prochain nettoyage »).
  if (!isAdmin(hass)) return [];
  // Requêtes lancées en parallèle (une par appareil, puis par automatisation).
  const related = await Promise.all(
    (device.device_ids ?? []).map((deviceId) =>
      hass.callWS<Record<string, string[]>>({ type: "search/related", item_type: "device", item_id: deviceId }),
    ),
  );
  const ids = [...new Set(related.flatMap((r) => r.automation ?? []))];
  const result = ids.map(async (entityId): Promise<RobotAutomation> => ({
    entityId,
    enabled: hass.states[entityId]?.state === "on",
    ...(await readRobotAutomation(hass, entityId)),
  }));
  return sortAutomations(await Promise.all(result));
};

/**
 * Automatisation, et ce que l'éditeur simple en lit : `simple`, ou `editable` si elle a été
 * complétée dans HA (bases modifiables, ajouts gardés).
 *
 * Seules celles qu'il sait lire sont relues dans le fichier de l'éditeur de HA (HA le relit en
 * entier à chaque demande) : à jour juste après un enregistrement, que HA recharge en tâche de
 * fond, et seule source qu'il peut réécrire. Absente du fichier (paquet YAML) ou sans identifiant
 * (YAML), il en créerait un double : modifiable dans HA seulement.
 */
const readRobotAutomation = async (hass: HomeAssistant, entityId: string): Promise<Omit<RobotAutomation, "entityId" | "enabled">> => {
  const read = (config: Config) => ({ ...refOf(hass, entityId, { config }), simple: parseConfig(config), editable: parseEditable(config) });
  const listed = refOf(hass, entityId, await loadedConfig(hass, entityId));
  const known = listed.config && read(listed.config);
  if (!isSafeId(listed.id) || (known && !known.simple && !known.editable)) return listed;
  try {
    const file = await readAutomationFile(hass, listed.id);
    return file ? read(file) : listed;
  } catch {
    // Fichier illisible sur le moment (HA occupé, coupure) : il est relu avant tout enregistrement.
    return known ?? { ...listed, unread: true };
  }
};

/**
 * Toutes les automatisations de Home Assistant (configuration comprise). Pour reprendre la
 * correction d'une bascule : celles qui visent un identifiant disparu ne sont plus liées au
 * robot, `search/related` ne les trouve plus.
 */
export const listAllAutomations = (hass: HomeAssistant) =>
  Promise.all(
    Object.keys(hass.states)
      .filter((e) => e.startsWith("automation."))
      .map(async (entityId) => refOf(hass, entityId, await loadedConfig(hass, entityId))),
  );

/**
 * Automatisation telle qu'elle est maintenant dans le fichier de l'éditeur de HA ; undefined si
 * elle n'y est pas (supprimée, ou définie en YAML). Toute autre erreur est laissée à l'appelant.
 * Administrateur seulement : aux autres, HA répond 401, qu'il compte comme une connexion ratée
 * (notification, voire bannissement de l'adresse IP).
 */
export const readAutomationFile = async (hass: HomeAssistant, id: string): Promise<Config | undefined> => {
  const config = await hass.callApi<Config>("GET", `config/automation/config/${encodeURIComponent(id)}`).catch((err: unknown) => {
    if ((err as { status_code?: number } | null)?.status_code === 404) return undefined;
    throw err;
  });
  return config && typeof config === "object" ? { ...config, id: config.id ?? id } : undefined;
};

/** Étiquette et catégorie « Dreame Control » (créées si besoin). */
const ensureOrganisation = async (hass: HomeAssistant): Promise<{ label: string; category: string }> => {
  const labels = await hass.callWS<Array<{ label_id: string; name: string }>>({ type: "config/label_registry/list" });
  const label =
    labels.find((l) => l.name === LABEL_NAME)?.label_id ??
    (await hass.callWS<{ label_id: string }>({ type: "config/label_registry/create", name: LABEL_NAME, icon: "mdi:robot-vacuum" })).label_id;
  const categories = await hass.callWS<Array<{ category_id: string; name: string }>>({ type: "config/category_registry/list", scope: "automation" });
  const category =
    categories.find((c) => c.name === LABEL_NAME)?.category_id ??
    (await hass.callWS<{ category_id: string }>({ type: "config/category_registry/create", scope: "automation", name: LABEL_NAME, icon: "mdi:robot-vacuum" })).category_id;
  return { label, category };
};

interface RegistryEntry {
  entity_id: string;
  platform: string;
  unique_id: string;
  labels?: string[];
  categories?: Record<string, string | null>;
}

/**
 * Attend l'entrée de registre d'une automatisation qui vient d'être enregistrée.
 * L'entité est repérée dans les états à jour (`current`, l'objet hass reçu à l'appel
 * ne change plus), puis lue seule avec entity_registry/get. Relecture complète du
 * registre seulement en dernier recours.
 */
const waitForEntry = async (hass: HomeAssistant, id: string, current?: () => HomeAssistant | undefined): Promise<RegistryEntry | undefined> => {
  for (let i = 0; i < 20; i++) {
    const states = (current?.() ?? hass).states;
    const entityId = Object.keys(states).find((e) => e.startsWith("automation.") && states[e].attributes.id === id);
    if (entityId) return hass.callWS<RegistryEntry>({ type: "config/entity_registry/get", entity_id: entityId });
    if (i === 10 || i === 19) {
      const entries = await entityRegistry<RegistryEntry>(hass);
      const found = entries.find((e) => e.platform === "automation" && e.unique_id === id);
      if (found) return found;
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  return undefined;
};

/** Rangement impossible : l'entité de l'automatisation n'est pas (encore) apparue. */
export const ORGANISE_ENTITY_NOT_FOUND = "automation entity not found";

/**
 * Range l'automatisation : étiquette « Dreame Control » ajoutée (les autres sont
 * gardées) et catégorie « Dreame Control » si elle n'en a pas déjà une.
 * @returns message d'erreur si le rangement a échoué (l'automatisation, elle, est enregistrée).
 */
const organise = async (hass: HomeAssistant, id: string, current?: () => HomeAssistant | undefined): Promise<string | undefined> => {
  try {
    const { label, category } = await ensureOrganisation(hass);
    const entry = await waitForEntry(hass, id, current);
    if (!entry) return ORGANISE_ENTITY_NOT_FOUND;
    const labels = entry.labels ?? [];
    const update: Record<string, unknown> = {};
    if (!labels.includes(label)) update.labels = [...labels, label];
    if (!entry.categories?.automation) update.categories = { ...entry.categories, automation: category };
    if (Object.keys(update).length) {
      await hass.callWS({ type: "config/entity_registry/update", entity_id: entry.entity_id, ...update });
    }
    return undefined;
  } catch (err) {
    return errorText(err, hass);
  }
};

/**
 * Enregistre puis range l'automatisation (à chaque enregistrement : rattrape
 * celles qui n'ont pas encore l'étiquette ou la catégorie).
 * @returns message si le rangement a échoué ; l'automatisation est enregistrée quand même
 *   (pas d'exception : un nouvel essai créerait un doublon).
 */
export const saveAutomation = async (
  hass: HomeAssistant,
  config: Record<string, unknown>,
  current?: () => HomeAssistant | undefined,
): Promise<string | undefined> => {
  await hass.callApi("POST", `config/automation/config/${encodeURIComponent(String(config.id))}`, config);
  return organise(hass, String(config.id), current);
};

export const deleteAutomation = (hass: HomeAssistant, id: string) =>
  hass.callApi("DELETE", `config/automation/config/${encodeURIComponent(id)}`);

/** Compteur : deux identifiants créés dans la même milliseconde (import) restent distincts. */
let idSeq = 0;
export const newAutomationId = () => `${OWN_ID}${Date.now().toString(36)}_${(idSeq++).toString(36)}`;

/** Ouvre l'éditeur d'automatisations de HA. */
export const openInHa = (id?: string) => {
  const path = id ? `/config/automation/edit/${encodeURIComponent(id)}` : "/config/automation/dashboard";
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
};
