// Accès au backend : commandes WebSocket dreame_control/* et services.

import type { HassEntity, HomeAssistant } from "./ha-types";
import { localize, type StringKey } from "./i18n";
import type { RawMap } from "./map/model";
import type { Background, CleaningZone, LocalFloors } from "./map/local-map";

export const DOMAIN = "dreame_control";

export interface DeviceInfo {
  entry_id: string;
  name: string;
  /** Nom de l'appareil dans HA (renommé par l'utilisateur, sinon d'origine) : préfixe des noms des entités. */
  device_name?: string | null;
  model: string | null;
  firmware: string | null;
  /** Entités par plateforme puis par clé (suffixe du unique_id). */
  entities: Record<string, Record<string, string>>;
  /** Appareils HA du robot (Dreame Control et Dreame Vacuum) : automatisations liées. */
  device_ids?: string[];
  /** Fonctions gérées par le robot (floor_material, segment_visibility, wifi_map…). */
  capabilities?: Record<string, boolean>;
  /** Identifiant stable du robot (le même après réinstallation de l'intégration). */
  robot_id?: string;
  /** Seuil d'usure (%) réglé dans les notifications : à partir de là, un consommable est signalé. */
  wear_threshold?: number;
  /** Gardé de la liste précédente (`keepStarting`) : le serveur ne le liste pas encore. */
  starting?: boolean;
}

/**
 * Nettoyage en cours suivi par l'intégration : passages demandés au lancement depuis Home
 * Assistant (`null` : lancé autrement), temps de nettoyage (min) à la dernière hausse de surface,
 * minutes déjà passées sans hausse de surface (périodes closes), pièces terminées (absent : aucune).
 */
export interface TaskInfo {
  repeats: number | null;
  area_at: number | null;
  stall?: number;
  done?: number[];
}

export interface MapEvent {
  map: RawMap;
  names: Record<string, string>;
  /** Absent hors nettoyage. */
  task?: TaskInfo | null;
}

const fetchDevices = (hass: HomeAssistant) =>
  hass.callWS<DeviceInfo[]>({ type: `${DOMAIN}/devices` });

/**
 * Liste des robots. Si Home Assistant ne répond pas encore (démarrage), nouvel
 * essai toutes les 10 s tant que `alive()` ; `undefined` si on abandonne.
 */
export const loadDevices = async (hass: HomeAssistant, alive: () => boolean): Promise<DeviceInfo[] | undefined> => {
  for (;;) {
    try {
      return await fetchDevices(hass);
    } catch {
      await new Promise((r) => setTimeout(r, 10_000));
      if (!alive()) return undefined;
    }
  }
};

/** La liste des robots n'est plus à jour (entités renommées par la bascule, seuil d'usure changé). */
export const DEVICES_CHANGED = "dc-devices-changed";
/** Toute la page la relit : autres cartes et fenêtre ouverte, même si l'onglet d'où vient le changement est fermé. */
export const notifyDevicesChanged = () => window.dispatchEvent(new Event(DEVICES_CHANGED));

/** Aspirateurs de l'intégration inscrits dans HA (robot démarré ou non), cherchés une fois par version du registre. */
let registry: HomeAssistant["entities"];
let registered: string[] = [];
const registeredVacuums = (hass: HomeAssistant): string[] => {
  if (hass.entities !== registry) {
    registry = hass.entities;
    registered = Object.values(registry ?? {})
      .filter((e) => e.platform === DOMAIN && e.entity_id.startsWith("vacuum."))
      .map((e) => e.entity_id);
  }
  return registered;
};

/** Aspirateurs dont le serveur n'a pas listé le robot : il ne liste que les robots démarrés. */
const unlistedVacuums = (hass: HomeAssistant, devices: DeviceInfo[]): string[] => {
  const listed = devices.filter((d) => !d.starting).map(vacuumEntityOf);
  return registeredVacuums(hass).filter((id) => !listed.includes(id));
};

/**
 * Liste relue pendant un redémarrage de HA : un robot connu de la page mais pas encore démarré
 * n'y est pas. Il garde sa place, sinon la page passerait sur un autre robot. Supprimé ou
 * désactivé, il a aussi quitté le registre de HA et disparaît.
 */
export const keepStarting = (hass: HomeAssistant, listed: DeviceInfo[], known: DeviceInfo[]): DeviceInfo[] => {
  const waiting = unlistedVacuums(hass, listed);
  const list = [...listed];
  known.forEach((d, i) => {
    const kept = waiting.includes(vacuumEntityOf(d) ?? "") && !listed.some((l) => l.entry_id === d.entry_id);
    if (kept) list.splice(i, 0, { ...d, starting: true });
  });
  return list;
};

/**
 * Liste des robots périmée, à recharger :
 * - vide (HA encore en démarrage, intégration pas encore chargée) ;
 * - le robot demandé (`wanted`) n'y figure pas ;
 * - un aspirateur connu n'existe plus dans HA (entités renommées ailleurs) ;
 * - un aspirateur fonctionne sans que le serveur ait listé son robot : démarré après les autres
 *   (`restored` : entité recréée par HA au démarrage, son intégration n'est pas encore prête).
 */
export const devicesStale = (hass: HomeAssistant, devices: DeviceInfo[], wanted?: string) =>
  !devices.length ||
  (!!wanted && !devices.some((d) => d.entry_id === wanted)) ||
  devices.some((d) => {
    const id = vacuumEntityOf(d);
    return !id || !hass.states[id];
  }) ||
  unlistedVacuums(hass, devices).some((id) => hass.states[id] && !hass.states[id].attributes.restored);

/** Robot choisi dans la configuration (le premier si aucun) ; `undefined` s'il n'existe plus. */
export const pickDevice = (devices: DeviceInfo[], entryId?: string) =>
  entryId ? devices.find((d) => d.entry_id === entryId) : devices[0];

/**
 * Flux du serveur, jusqu'à la prochaine coupure : la vue se réabonne elle-même à la reconnexion
 * (`MapSubscription`), chaque flux partirait sinon deux fois.
 */
const openStream = <T>(hass: HomeAssistant, type: string, entryId: string, callback: (event: T) => void) =>
  hass.connection.subscribeMessage<T>(callback, { type, entry_id: entryId }, { resubscribe: false });

/** Carte en direct ; {reload: true} si l'intégration est rechargée. */
export const subscribeMap = (hass: HomeAssistant, entryId: string, callback: (event: MapEvent) => void) =>
  openStream(hass, `${DOMAIN}/map/subscribe`, entryId, callback);

/**
 * Carte native en direct, sans robot ni trajet : {image (PNG base64), calibration, map_id},
 * envoyée seulement quand l'image change ; {reload: true} si l'intégration est rechargée.
 */
export const subscribeNativeMap = (hass: HomeAssistant, entryId: string, callback: (event: unknown) => void) =>
  openStream(hass, `${DOMAIN}/map/native/subscribe`, entryId, callback);

/** Ajouts gardés par HA (image de fond, zones de nettoyage), puis chaque changement. */
export const subscribeLocalMap = (hass: HomeAssistant, entryId: string, callback: (event: { floors?: LocalFloors }) => void) =>
  openStream(hass, `${DOMAIN}/local_map/subscribe`, entryId, callback);

/** Image de fond d'un étage ; `null` la retire (l'image envoyée est alors supprimée). */
export const setBackground = (hass: HomeAssistant, entryId: string, floor: number, background: Background | null) =>
  hass.callWS<null>({ type: `${DOMAIN}/local_map/background`, entry_id: entryId, floor, background });

/** Zones de nettoyage d'un étage (remplacées en bloc) ; nom déjà pris : erreur « duplicate_name ». */
export const setCleaningZones = (hass: HomeAssistant, entryId: string, floor: number, zones: CleaningZone[]) =>
  hass.callWS<null>({ type: `${DOMAIN}/local_map/zones`, entry_id: entryId, floor, zones });

/** Préfixe du nom des images envoyées par Dreame Control : seules celles-ci peuvent servir de fond
 *  et être supprimées par l'intégration (jamais une photo de profil). Même valeur dans local_map.py. */
export const IMAGE_PREFIX = "dreame_control_";

/** Envoie une image à HA (intégration image_upload) ; renvoie son identifiant. */
export const uploadImage = async (hass: HomeAssistant, file: Blob, name: string): Promise<string> => {
  if (!hass.fetchWithAuth) throw new Error("upload unavailable");
  const form = new FormData();
  form.append("file", file, IMAGE_PREFIX + name);
  const res = await hass.fetchWithAuth("/api/image/upload", { method: "POST", body: form }).catch((err: unknown) => {
    // Home Assistant injoignable : le navigateur ne rejette qu'une TypeError, au texte propre à chacun.
    throw err instanceof TypeError ? Object.assign(err, { code: "connection_lost" }) : err;
  });
  if (!res.ok) throw Object.assign(new Error(`HTTP ${res.status}`), { code: res.status === 413 ? "image_too_large" : "upload_failed" });
  return ((await res.json()) as { id: string }).id;
};

/** Supprime une image envoyée qui n'a finalement pas servi (échec de l'enregistrement). */
export const deleteImage = (hass: HomeAssistant, imageId: string) => hass.callWS<null>({ type: "image/delete", image_id: imageId });

/** Carte d'un nettoyage passé : `ts` (date exacte) prime sur la position `index`. */
export const fetchHistoryMap = (hass: HomeAssistant, entryId: string, index: number, ts?: number) =>
  hass.callWS<MapEvent>({ type: `${DOMAIN}/map/history`, entry_id: entryId, index, ...(ts ? { ts } : {}) });

/** Entité d'une plateforme par clé, sinon la première trouvée si `fallback`. */
export const entityOf = (
  device: DeviceInfo,
  platform: string,
  key?: string,
  fallback = false,
): string | undefined => {
  const list = device.entities[platform];
  if (!list) return undefined;
  if (key && list[key]) return list[key];
  return fallback ? Object.values(list)[0] : undefined;
};

export const vacuumEntityOf = (device: DeviceInfo) => entityOf(device, "vacuum", undefined, true);

/** État de l'aspirateur du robot ; undefined sans robot ou sans état. */
export const vacuumOf = (hass?: HomeAssistant, device?: DeviceInfo): HassEntity | undefined => {
  const id = device && vacuumEntityOf(device);
  return id ? hass?.states[id] : undefined;
};

/** Robot injoignable : HA ne garde rien de ses entités (« aucun nettoyage », « tout va bien » seraient faux). */
export const isOffline = (hass?: HomeAssistant, device?: DeviceInfo): boolean => vacuumOf(hass, device)?.state === "unavailable";

/**
 * Batterie du robot (%), que l'intégration publie dans « battery » ; « battery_level », l'attribut
 * historique de Home Assistant, reste lu s'il est là. undefined : inconnue.
 */
export const batteryOf = (vacuum?: HassEntity): number | undefined => {
  const level = vacuum?.attributes.battery_level ?? vacuum?.attributes.battery;
  return level == null ? undefined : Number(level);
};

/**
 * Noms des pièces traduits par l'intégration (attribut « rooms » de l'aspirateur),
 * pour la carte SÉLECTIONNÉE seulement : les numéros de pièce se répètent d'un étage
 * à l'autre. Préférer `roomNamesFor`, qui choisit selon l'étage de la carte affichée.
 */
const roomNamesOf = (vacuum?: HassEntity): Record<string, string> => {
  const rooms = vacuum?.attributes.rooms as Record<string, Array<{ id: number; name: string }>> | undefined;
  const maps = Object.entries(rooms ?? {});
  const selected = vacuum?.attributes.selected_map as string | undefined;
  const list = maps.find(([name]) => name === selected)?.[1] ?? (maps.length === 1 ? maps[0][1] : []);
  const names: Record<string, string> = {};
  for (const r of list ?? []) names[String(r.id)] = r.name;
  return names;
};

/**
 * Noms des pièces d'une carte reçue : noms traduits de l'aspirateur si la carte
 * est celle de l'étage sélectionné (« Cuisine » plutôt que « Kitchen »), sinon
 * les noms envoyés avec la carte (autre étage : les numéros ne correspondent pas).
 */
export const roomNamesFor = (map: RawMap, serverNames: Record<string, string>, vacuum?: HassEntity): Record<string, string> => {
  const floor = map.saved_map_id || map.map_id;
  const selected = vacuum?.attributes.selected_map_id;
  const sameFloor = floor != null && selected != null && Number(selected) === Number(floor);
  return sameFloor ? { ...serverNames, ...roomNamesOf(vacuum) } : serverNames;
};

/**
 * L'étage affiché est-il celui sélectionné sur le robot ? Les réglages de pièce amont
 * (pièces masquées, sols) s'appliquent à l'étage sélectionné, et basculeraient le robot
 * d'étage si on leur passait un autre map_id : on refuse plutôt côté interface.
 * Étage sélectionné inconnu (attribut absent) : rien à comparer.
 */
export const isDisplayedFloorSelected = (floorId: number | undefined, vacuum?: HassEntity): boolean => {
  const selected = vacuum?.attributes.selected_map_id;
  if (floorId === undefined || selected == null || selected === "") return true;
  return Number(selected) === floorId;
};

/** Choix d'une liste de HA. Refus : Home Assistant l'affiche déjà, pas de rejet non géré en plus. */
export const selectOption = (hass: HomeAssistant, entityId: string, option: string): void => {
  hass.callService("select", "select_option", { entity_id: entityId, option }).catch(() => undefined);
};

export const callVacuum = (hass: HomeAssistant, service: string, entityId: string) =>
  hass.callService("vacuum", service, { entity_id: entityId });

export const callDreame = (
  hass: HomeAssistant,
  service: string,
  entityId: string,
  data: Record<string, unknown> = {},
) => hass.callService(DOMAIN, service, { entity_id: entityId, ...data });

// --- Éditeur de carte -------------------------------------------------------

export interface Restrictions {
  walls: number[][];
  zones: number[][];
  no_mops: number[][];
}

export interface Snapshot {
  id: string;
  ts: number;
  map_id: number | null;
  /** Vrai : `map_id` est l'étage (carte enregistrée). Absent (anciennes versions) : il peut
   *  être l'identifiant de la carte en direct de cet étage. */
  floor_key?: boolean;
  /** Vrai : des zones étaient en biais, `data` n'en garde que le rectangle droit. */
  angled?: boolean;
  reason: "edit" | "restore";
  data: Restrictions;
}

/**
 * `confirmed` : le robot les a acceptées (faux : envoyées, pas encore de réponse).
 * @param mapId carte sur laquelle les zones ont été dessinées (refus du serveur si elle a changé).
 */
export const saveRestrictions = (hass: HomeAssistant, entryId: string, data: Restrictions, mapId?: number) =>
  hass.callWS<{ confirmed?: boolean } | null>({
    type: `${DOMAIN}/restrictions/save`,
    entry_id: entryId,
    ...data,
    ...(mapId !== undefined ? { map_id: mapId } : {}),
  });

/** Éléments de carte enregistrés par le serveur (verrou, étage, sauvegarde du robot). */
export interface MapObjects {
  carpets?: unknown[];
  deleted_carpets?: unknown[];
  virtual_thresholds?: unknown[];
  furnitures?: unknown[];
  curtains?: unknown[];
}

/**
 * Tapis, seuils, meubles et rideaux : une seule commande serveur (même protection que les
 * zones, et `confirmed`). Erreur `partial` : une partie a été appliquée (détail dans le message).
 */
export const saveMapObjects = (hass: HomeAssistant, entryId: string, objects: MapObjects, mapId?: number, skipBackup = false) =>
  hass.callWS<{ applied: string[]; confirmed?: boolean } | null>({
    type: `${DOMAIN}/map_objects/save`,
    entry_id: entryId,
    ...objects,
    ...(mapId !== undefined ? { map_id: mapId } : {}),
    ...(skipBackup ? { skip_backup: true } : {}),
  });

export const listHistory = (hass: HomeAssistant, entryId: string) =>
  hass.callWS<Snapshot[]>({ type: `${DOMAIN}/history/list`, entry_id: entryId });

/** Versions de zones d'un fichier de sauvegarde ajoutées à l'historique ; renvoie le nombre ajouté. */
export const importHistory = (hass: HomeAssistant, entryId: string, snapshots: Snapshot[]) =>
  hass.callWS<{ added: number }>({ type: `${DOMAIN}/history/import`, entry_id: entryId, snapshots });

/** Restauration d'une version de zones ; `confirmed: false` = envoyée, le robot n'a pas encore répondu. */
export const restoreSnapshot = (hass: HomeAssistant, entryId: string, snapshotId: string) =>
  hass.callWS<{ confirmed?: boolean } | null>({ type: `${DOMAIN}/history/restore`, entry_id: entryId, snapshot_id: snapshotId });

export type RoomEdit =
  | { op: "merge"; segments: number[] }
  | { op: "split"; segment: number; line: number[] }
  | { op: "rename"; segment: number; name: string };

/**
 * Renommer : `confirmed: false` = envoyé, le robot n'a pas encore répondu.
 * @param skipBackup continuer sans la sauvegarde de carte du robot (après confirmation).
 * @param mapId étage sur lequel l'utilisateur a choisi les pièces (refus « other_map » si le robot a changé d'étage).
 */
export const editRooms = (hass: HomeAssistant, entryId: string, edit: RoomEdit, skipBackup = false, mapId?: number) =>
  hass.callWS<{ confirmed?: boolean } | null>({
    type: `${DOMAIN}/rooms/edit`,
    entry_id: entryId,
    ...edit,
    ...(skipBackup ? { skip_backup: true } : {}),
    ...(mapId !== undefined ? { map_id: mapId } : {}),
  });

/** Réglage de pièce ou de tapis (identifiants et valeurs comme les actions amont). */
export type RoomSetting =
  | { setting: "hidden_segments"; segments: number[] }
  | { setting: "floor_material"; material: Record<string, number[]> }
  | { setting: "cleaning_sequence"; segments: number[] }
  | { setting: "carpet_type" | "carpet_cleaning"; carpet_id: number; object_type: number; value: number };

/**
 * Réglage de pièce ou de tapis par le serveur : robot joignable, une modification à la fois,
 * étage vérifié (refus « other_map » si `mapId` n'est plus l'étage du robot).
 */
export const saveRoomSetting = (hass: HomeAssistant, entryId: string, setting: RoomSetting, mapId?: number) =>
  hass.callWS<null>({
    type: `${DOMAIN}/rooms/settings`,
    entry_id: entryId,
    ...setting,
    ...(mapId !== undefined ? { map_id: mapId } : {}),
  });

/** Nouvelle carte après une cartographie : la garder ou revenir à l'ancienne (réponse du robot vérifiée). */
export const decideTemporaryMap = (hass: HomeAssistant, entryId: string, op: "keep" | "discard") =>
  hass.callWS<null>({ type: `${DOMAIN}/map/temporary`, entry_id: entryId, op });

/** Refus connus du serveur (robot_ops) : message traduit quand hass est fourni. */
const ERROR_KEYS: Record<string, StringKey> = {
  offline: "error_offline",
  busy: "error_busy",
  reloaded: "error_reloaded",
  refused: "error_refused",
  other_map: "error_other_map",
  other_floor: "error_other_floor",
  recovery_gone: "error_recovery_gone",
  recovery_changed: "error_recovery_changed",
  restore_failed: "error_restore_failed",
  running: "error_running",
  already_running: "error_already_running",
  map_unavailable: "error_map_unavailable",
  unauthorized: "admin_only",
  connection_lost: "error_connection_lost",
};

/** Utilisateur administrateur (actions de modification réservées par le serveur). Utilisateur
 *  pas encore connu (premier affichage) : non, aucune fonction réservée n'est appelée. */
export const isAdmin = (hass?: HomeAssistant) => hass?.user?.is_admin === true;

/** Home Assistant répond et a fini de démarrer (avant, ses automatisations ne sont pas encore toutes là). */
export const isRunning = (hass?: HomeAssistant) => hass?.connection.connected !== false && hass?.config?.state === "RUNNING";

/** Réglages Dreame Control de l'appareil (notifications, seuil d'usure…), avec leurs valeurs par défaut. */
export const getSettings = <T = { settings: Record<string, unknown> }>(hass: HomeAssistant, entryId: string) =>
  hass.callWS<T>({ type: `${DOMAIN}/settings/get`, entry_id: entryId });

/** Enregistre des réglages ; renvoie les valeurs réellement enregistrées par le serveur. */
export const setSettings = <T>(hass: HomeAssistant, entryId: string, settings: T) =>
  hass.callWS<T>({ type: `${DOMAIN}/settings/set`, entry_id: entryId, settings });

/** Entité renommée par la bascule : elle reprend l'identifiant qu'elle avait sous Dreame Vacuum. */
export interface Rename {
  from: string;
  to: string;
}

export interface MigrationPlan {
  available: boolean;
  /** Bascule interrompue (Home Assistant arrêté au milieu) : à terminer. */
  resume?: boolean;
  source_title?: string;
  renames?: Rename[];
  unmatched?: string[];
}

/** Plan de bascule depuis Dreame Vacuum (réservé aux administrateurs). */
export const migrationPlan = (hass: HomeAssistant, entryId: string) =>
  hass.callWS<MigrationPlan>({ type: `${DOMAIN}/migration/plan`, entry_id: entryId });

/** Détail de l'erreur en cours du robot (explication, photo). */
export const errorDetails = <T>(hass: HomeAssistant, entryId: string) => hass.callWS<T>({ type: `${DOMAIN}/error`, entry_id: entryId });

/** Carte de couverture Wi-Fi. */
export const fetchWifiMap = (hass: HomeAssistant, entryId: string) => hass.callWS<MapEvent>({ type: `${DOMAIN}/map/wifi`, entry_id: entryId });

/** Registre des entités de HA (désactivées comprises). */
export const entityRegistry = <T>(hass: HomeAssistant) => hass.callWS<T[]>({ type: "config/entity_registry/list" });

/**
 * Codes dont le message du serveur apporte un détail utile (motif de l'échec, éléments
 * déjà appliqués…) : phrase traduite suivie de ce détail.
 */
const DETAIL_KEYS: Record<string, StringKey> = {
  backup_failed: "error_backup_failed",
  partial: "error_partial",
  failed: "error_failed",
  invalid_format: "error_invalid_format",
  not_found: "error_not_found",
  duplicate_name: "error_duplicate_name",
};

/** Texte brut d'une erreur (WebSocket, hass.callApi, exception). */
const rawText = (err: unknown): string => {
  // hass.callApi rejette avec { error, status_code, body } (sans message).
  const e = err as { message?: string; error?: unknown; body?: { message?: string } | null } | null;
  if (typeof e?.message === "string") return e.message;
  if (typeof e?.body?.message === "string") return e.body.message;
  if (typeof e?.error === "string") return e.error;
  return typeof err === "string" ? err : JSON.stringify(err);
};

/** Liaison coupée : `home-assistant-js-websocket` rejette 3, ou { error: { code: 3 } } ; `hass.callApi`, ce texte. */
const CONNECTION_LOST: readonly unknown[] = [3, "Request error"];

/** Code d'une erreur (WebSocket de HA, RobotError du serveur, liaison coupée) ; absent : undefined. */
export const errorCode = (err: unknown): string | undefined => {
  const e = err as { code?: string; error?: string | { code?: unknown } } | null | undefined;
  const cause = typeof e?.error === "object" ? e.error?.code : e?.error;
  return [err, cause].some((c) => CONNECTION_LOST.includes(c)) ? "connection_lost" : e?.code;
};

/** Message lisible d'une erreur WebSocket. */
export const errorText = (err: unknown, hass?: HomeAssistant): string => {
  const code = errorCode(err) ?? "";
  const key = ERROR_KEYS[code];
  if (key && hass) return localize(hass, key);
  const detailKey = DETAIL_KEYS[code];
  if (detailKey && hass) {
    const detail = rawText(err);
    return detail && detail !== code ? `${localize(hass, detailKey)} (${detail})` : localize(hass, detailKey);
  }
  return rawText(err);
};

// --- Gestion des cartes -------------------------------------------------------

export interface RecoveryInfo {
  index: number;
  ts: number | null;
  type: "edited" | "original" | "backup" | "unknown";
  /** Empreinte de la version : la désigne sans dépendre de sa position (qui change). */
  name?: string | null;
}

export interface RobotMap {
  map_id: number;
  map_index: number;
  custom_name: string | null;
  selected: boolean;
  recovery: RecoveryInfo[];
}

export interface MapsInfo {
  maps: RobotMap[];
  multi_map: boolean;
  can_recover: boolean;
  running: boolean;
}

export const listMaps = (hass: HomeAssistant, entryId: string) =>
  hass.callWS<MapsInfo>({ type: `${DOMAIN}/maps/list`, entry_id: entryId });

/** `name` : empreinte de la version ; le serveur refuse (recovery_changed) si la liste a changé. */
export const fetchRecoveryMap = (hass: HomeAssistant, entryId: string, mapId: number, index: number, name?: string | null) =>
  hass.callWS<MapEvent>({ type: `${DOMAIN}/map/recovery`, entry_id: entryId, map_id: mapId, index, ...(name ? { name } : {}) });

export type MapAction =
  | { op: "restore"; map_id: number; index: number; name?: string; skip_backup?: boolean }
  | { op: "rename"; map_id: number; name: string }
  | { op: "delete"; map_id: number }
  | { op: "select"; map_id: number }
  | { op: "fast_mapping" };

/** Renommage : `confirmed` faux si le robot n'a pas encore répondu (envoi fait quand même). */
export const mapAction = (hass: HomeAssistant, entryId: string, action: MapAction) =>
  hass.callWS<{ confirmed?: boolean } | null>({ type: `${DOMAIN}/maps/action`, entry_id: entryId, ...action });
