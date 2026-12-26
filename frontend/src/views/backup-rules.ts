// Règles de l'import d'une sauvegarde (sans interface : testées à part).

import {
  type EditableSchedule,
  EDITOR_CLEAN_KEYS,
  isSafeId,
  type LiveFloor,
  notTodaySensor,
  objectList,
  parseConfig,
  parseEditable,
  scheduleFloor,
  type SimpleSchedule,
  usesMap,
} from "./automations";
import { RECHECK_ALIAS } from "./automation-model";
import { readRecheck } from "./automation-recheck";
import { entitiesOfCondition, entitiesOfTemplate } from "./presence-rules";

/** Ce qu'il faut savoir du fichier pour décider. */
export interface BackupOrigin {
  /** Identifiant stable du robot (garde sa valeur après réinstallation de l'intégration). */
  robot_id?: string;
  /** Robot d'origine (absent des anciennes sauvegardes). */
  entry_id?: string;
  /** Nom du robot d'origine. */
  device: string;
  /** Étage des zones (absent des anciennes sauvegardes ; v1.0.0 : carte en direct). */
  map_id?: number | null;
}

/** Robot actuel. */
export interface CurrentRobot {
  robot_id?: string;
  entry_id: string;
  name: string;
}

/**
 * Sauvegarde d'un autre robot. Avec l'identifiant d'origine : comparaison exacte. Ancien
 * fichier sans identifiant : comparaison par nom — un nom différent compte comme un autre
 * robot (rien de son contenu lié aux pièces n'est alors importé).
 */
export const isOtherRobot = (p: BackupOrigin, robot: CurrentRobot): boolean => {
  // Identifiant stable d'abord : le même robot réinstallé reçoit un nouvel entry_id.
  if (p.robot_id && robot.robot_id) return p.robot_id !== robot.robot_id;
  return p.entry_id ? p.entry_id !== robot.entry_id : p.device !== robot.name;
};

/**
 * Étage à annoncer au serveur pour les zones du fichier (il refuse un autre étage).
 * - Fichier avec un étage : cet étage ; une valeur de la v1.0.0 (carte en direct, inconnue
 *   comme étage) est rapportée à l'étage affiché, comme pour les programmations.
 * - Fichier sans étage (ancienne sauvegarde, l'utilisateur a confirmé) : l'étage affiché.
 * Jamais « rien » quand un étage est connu : le serveur vérifie toujours.
 */
export const zonesFloor = (
  fileMapId: number | null | undefined,
  live: LiveFloor | undefined,
  knownFloors: readonly number[],
): number | undefined => {
  if (fileMapId == null) return live?.floorId;
  return scheduleFloor(fileMapId, live, knownFloors) ?? undefined;
};

/** Raison qui interdit de restaurer les zones (et l'historique) du fichier, sinon undefined. */
export const zonesBlocked = (
  p: BackupOrigin,
  robot: CurrentRobot,
  live: LiveFloor | undefined,
  knownFloors: readonly number[],
): "import_zones_other_robot" | "import_zones_other_map" | undefined => {
  if (isOtherRobot(p, robot)) return "import_zones_other_robot";
  if (p.map_id != null && live && zonesFloor(p.map_id, live, knownFloors) !== live.floorId) return "import_zones_other_map";
  return undefined;
};

/**
 * Choix d'une liste (puissance, mode, eau…) dans une programmation importée : gardé si le robot
 * le propose, ou si ses choix ne sont pas connus (robot hors ligne : ne rien effacer à l'aveugle).
 */
export const keepOption = (value: string | null, options: readonly string[]): string | null =>
  value && (!options.length || options.includes(value)) ? value : null;

/** Réglages que ce robot sait appliquer : choix de ses listes et interrupteurs, par clé. */
export interface RobotSettings {
  selects: Record<string, readonly string[]>;
  switches: readonly string[];
}

const keepSettings = (settings: SimpleSchedule["settings"], robot: RobotSettings): SimpleSchedule["settings"] =>
  Object.fromEntries(
    Object.entries(settings).filter(([key, value]) =>
      typeof value === "string" ? key in robot.selects && keepOption(value, robot.selects[key]) !== null : robot.switches.includes(key),
    ),
  );

/**
 * Texte lu comme un modèle par Home Assistant. Celui d'un fichier importé serait exécuté à chaque
 * départ (données d'une action) : une programmation qui en contient est refusée en entier.
 */
const hasTemplate = (s: SimpleSchedule): boolean => /\{[{%#]/.test(JSON.stringify(s));

/** Programmation importable : identifiant sûr, et programmation du Planning reconnue. */
export interface Importable {
  id: string;
  schedule: SimpleSchedule;
  /** Automatisation du fichier : sert à dire ce qui n'en est pas repris, jamais envoyée à HA. */
  config: Record<string, any>;
}

/**
 * Programmations du fichier qu'on sait relire (complétées dans Home Assistant comprises, sans
 * leurs ajouts) ; les autres sont ignorées (et comptées).
 */
export const importablesOf = (automations: unknown[]): Importable[] =>
  automations.flatMap((a) => {
    if (!a || typeof a !== "object") return [];
    const config = a as Record<string, unknown>;
    let schedule: SimpleSchedule | undefined;
    try {
      // Fichier fourni par l'utilisateur : une forme inattendue ne doit pas casser l'affichage.
      schedule = isSafeId(config.id) ? (parseConfig(config) ?? parseEditable(config)?.schedule) : undefined;
    } catch {
      schedule = undefined;
    }
    return schedule && !hasTemplate(schedule) ? [{ id: config.id as string, schedule, config }] : [];
  });

/**
 * Retouches faites dans l'éditeur de Home Assistant, que le Planning garde sans les représenter :
 * déclencheurs et conditions ajoutés, règle de présence modifiée, étape désactivée, donnée
 * ajoutée au nettoyage. En texte, pour comparer deux versions d'une automatisation.
 */
const touchesOf = (config: Record<string, any>): string[] => {
  const foreign = parseEditable(config)?.foreign;
  const steps = [...(objectList(config.conditions ?? config.condition) ?? []), ...(objectList(config.actions ?? config.action) ?? [])];
  const own = steps
    .filter((s) => typeof s.alias === "string" && s.alias.startsWith("dc:"))
    .flatMap((s): unknown[] => {
      const off = s.enabled === false ? [[s.alias, "off"]] : [];
      if (s.alias === "dc:away" && entitiesOfCondition(s) === null) return [...off, s];
      if (s.alias === "dc:wait_away" && entitiesOfTemplate(s.wait_template) === null) return [...off, s.wait_template];
      if (s.alias === "dc:not_today" && !notTodaySensor(s.value_template)) return [...off, s];
      if (s.alias === "dc:clean" || s.alias === "dc:clean_all") return Object.entries(s.data ?? {}).filter(([key]) => !EDITOR_CLEAN_KEYS.includes(key));
      // Vérification d'après l'attente : ses conditions peuvent être désactivées une à une.
      if (s.alias === RECHECK_ALIAS) return [...off, ...(readRecheck(s)?.ours ?? []).filter((c) => c.enabled === false).map((c) => [s.alias, c.alias, "off"])];
      return off;
    });
  return [...(foreign?.triggers ?? []), ...(foreign?.conditions ?? []), ...own].map((touch) => JSON.stringify(touch));
};

/**
 * Des retouches de l'automatisation du fichier manquent dans celle qui est enregistrée : recréée
 * (le contenu du fichier n'est jamais recopié), ou retouchée autrement depuis dans HA.
 */
export const losesTouches = (file: Record<string, any>, saved: Record<string, any>): boolean => {
  const kept = new Set(touchesOf(saved));
  return touchesOf(file).some((touch) => !kept.has(touch));
};

/**
 * Empreinte d'une programmation : même heure, mêmes jours, même nettoyage, mêmes réglages
 * (puissance, passages, réglages du robot, présence et ses entités, zones nommées, « pas deux fois ») = doublon.
 * Le nom n'en fait pas partie.
 */
export const signature = (s: SimpleSchedule) =>
  JSON.stringify([
    s.time.slice(0, 5),
    [...s.days].sort(),
    s.mode,
    [...s.rooms].sort((a, b) => a - b),
    s.zones,
    [...(s.namedZones ?? [])].sort(),
    s.mapId,
    s.suction,
    s.repeats,
    Object.entries(s.settings ?? {}).sort(([a], [b]) => a.localeCompare(b)),
    s.presence,
    s.presenceEntities ? [...s.presenceEntities].sort() : null,
    s.presence === "wait" ? s.waitHours : null,
    s.notToday,
    s.timeEnabled,
    [...s.extraTimes].sort(),
    s.triggers,
    s.conditions,
  ]);

/** Automatisation existante du robot (liste du Planning). */
export interface ExistingAutomation {
  id?: string;
  simple?: SimpleSchedule;
  /** Complétée dans HA : ses ajouts sont gardés par la fusion. */
  editable?: EditableSchedule;
  config?: Record<string, any>;
}

export type ImportStep =
  /** `dropped` : un réglage du fichier, inconnu de ce robot, a été retiré. */
  | { action: "save"; id: string; schedule: SimpleSchedule; current?: ExistingAutomation; dropped: boolean }
  | { action: "skip"; reason: "advanced" | "duplicate" | "other_robot_rooms" | "foreign" };

/**
 * Décision pour chaque programmation du fichier. Le contenu du fichier n'est jamais écrit
 * tel quel : la programmation est reconstruite pour le robot actuel par l'appelant.
 * - Autre robot : seuls les nettoyages complets (les numéros de pièce et les coordonnées
 *   des zones n'ont pas de sens sur un autre robot) ; nouvel identifiant ; pas de doublon.
 * - Même robot : même identifiant, fusionné avec l'automatisation existante ; une
 *   automatisation devenue « avancée » n'est pas touchée ; identifiant disparu de HA mais
 *   programmation identique déjà présente (recréée entre-temps) : doublon, ignorée.
 */
export const planImport = (
  items: readonly Pick<Importable, "id" | "schedule">[],
  opts: {
    otherRobot: boolean;
    existing: readonly ExistingAutomation[];
    suctions: readonly string[];
    settings: RobotSettings;
    live?: LiveFloor;
    knownFloors: readonly number[];
    newId: () => string;
    /**
     * Identifiants d'automatisations présentes dans HA mais hors de la liste de ce robot
     * (réorientées vers un autre appareil, ou sans rapport) : jamais écrasées par l'import.
     */
    foreignIds?: ReadonlySet<string>;
  },
): ImportStep[] => {
  const scheduleOf = (a: ExistingAutomation) => a.simple ?? a.editable?.schedule;
  const present = new Set(opts.existing.flatMap((a) => scheduleOf(a) ?? []).map(signature));
  return items.map(({ id, schedule: original }): ImportStep => {
    if (opts.otherRobot && usesMap(original)) return { action: "skip", reason: "other_robot_rooms" };
    const schedule: SimpleSchedule = {
      ...original,
      suction: keepOption(original.suction, opts.suctions),
      settings: keepSettings(original.settings, opts.settings),
      mapId: opts.otherRobot ? null : scheduleFloor(original.mapId, opts.live, opts.knownFloors),
    };
    const current = opts.otherRobot ? undefined : opts.existing.find((a) => a.id === id);
    if (current && !scheduleOf(current)) return { action: "skip", reason: "advanced" };
    if (!opts.otherRobot && !current && opts.foreignIds?.has(id)) return { action: "skip", reason: "foreign" };
    if (!current && present.has(signature(schedule))) return { action: "skip", reason: "duplicate" };
    present.add(signature(schedule));
    // Nouvel identifiant sauf pour mettre à jour la programmation de la liste, ou recréer une
    // programmation de Dreame Control : un autre identifiant absent de la liste peut être celui
    // d'une automatisation de l'utilisateur (entité masquée ou désactivée), jamais écrasée.
    const keep = !opts.otherRobot && (!!current || id.startsWith("dreame_control_"));
    const dropped = schedule.suction !== original.suction || Object.keys(schedule.settings).length < Object.keys(original.settings).length;
    return { action: "save", id: keep ? id : opts.newId(), schedule, current, dropped };
  });
};

/** Identifiants des automatisations de HA (attribut `id`) absentes de la liste du robot. */
export const foreignAutomationIds = (
  states: Record<string, { attributes: Record<string, unknown> }>,
  robotAutomations: readonly { id?: string }[],
): Set<string> => {
  const own = new Set(robotAutomations.map((a) => a.id).filter((id): id is string => !!id));
  const ids = Object.entries(states)
    .filter(([entityId]) => entityId.startsWith("automation."))
    .map(([, s]) => s.attributes.id)
    .filter((id): id is string => typeof id === "string" && !own.has(id));
  return new Set(ids);
};
