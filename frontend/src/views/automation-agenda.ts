// Programmations : prochain départ (Agenda), d'après l'automatisation.

import type { DeviceInfo } from "../api";
import type { HomeAssistant } from "../ha-types";
import { ALL_DAYS, WEEKDAYS } from "./days";
import { mapOfTemplate } from "./automation-parse";

/** Date et heure affichées par une horloge du fuseau `timeZone`. */
const wallClock = (d: Date, timeZone: string) => {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", { timeZone, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric" })
      .formatToParts(d)
      .map((p) => [p.type, Number(p.value)]),
  );
  return Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute);
};

/** Instant où l'horloge du fuseau affiche `wall` (heure « murale » exprimée en UTC). */
const fromWallClock = (wall: number, timeZone: string) => {
  const guess = wall - (wallClock(new Date(wall), timeZone) - wall);
  // Deuxième passe : corrige un changement d'heure entre les deux instants.
  return new Date(guess - (wallClock(new Date(guess), timeZone) - wall));
};

/**
 * Prochain instant, après `from`, où l'horloge du fuseau affiche l'une des heures `times`
 * (HH:MM) un des jours `days` (0 = lundi) ; `undefined` si aucun jour.
 */
export const nextAt = (times: readonly string[], days: readonly number[], from = new Date(), timeZone?: string): Date | undefined => {
  if (!days.length) return undefined;
  const tz = timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone;
  const today = new Date(wallClock(from, tz));
  let next: Date | undefined;
  for (const time of times) {
    const [h, m] = time.split(":").map(Number);
    // Deux semaines : un seul jour choisi, sauté au passage à l'heure d'été, renvoie à la suivante.
    for (let i = 0; i < 15; i++) {
      const wall = Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() + i, h, m);
      const weekday = (new Date(wall).getUTCDay() + 6) % 7; // 0 = lundi
      const at = fromWallClock(wall, tz);
      // Heure sautée au passage à l'heure d'été (02:30 n'existe pas ce jour-là) : comme HA, pas
      // de départ ce jour-là.
      if (wallClock(at, tz) !== wall) continue;
      if (at > from && days.includes(weekday)) {
        if (!next || at < next) next = at;
        break;
      }
    }
  }
  return next;
};

const asList = (v: unknown): any[] => (v == null ? [] : Array.isArray(v) ? v : [v]);
const weekdaysOf = (w: unknown): number[] => {
  const days = asList(w).map((d) => WEEKDAYS.indexOf(d)).filter((i) => i >= 0);
  return asList(w).length ? days : [...ALL_DAYS];
};

/** Heure écrite en clair (« 7:30 », « 10:00:00 ») en « HH:MM:SS » ; undefined sinon (entité…). */
const clockOf = (v: unknown): string | undefined => {
  const m = typeof v === "string" ? /^(\d{1,2}):([0-5]\d)(?::([0-5]\d))?$/.exec(v) : null;
  return m && Number(m[1]) < 24 ? `${m[1].padStart(2, "0")}:${m[2]}:${m[3] ?? "00"}` : undefined;
};

/**
 * Actions qui lancent un nettoyage. Même liste côté serveur (`schedules_api.CLEAN_SERVICES`,
 * vue réduite envoyée aux non-administrateurs).
 */
export const CLEAN_SERVICES = new Set([
  "vacuum.start",
  "vacuum.clean_area",
  "dreame_control.vacuum_clean_segment",
  "dreame_control.vacuum_clean_zone",
  "dreame_control.vacuum_clean_spot",
  "dreame_control.vacuum_start_shortcut",
  "dreame_control.vacuum_clean_named_zone",
  "dreame_vacuum.vacuum_clean_segment",
  "dreame_vacuum.vacuum_clean_zone",
  "dreame_vacuum.vacuum_clean_spot",
  "dreame_vacuum.vacuum_start_shortcut",
]);

/** Actions actives, celles des blocs (séquence, choix, si/sinon, en parallèle, répétition) comprises. */
const actionsOf = (node: unknown): any[] =>
  asList(node).flatMap((a) =>
    a && typeof a === "object" && a.enabled !== false
      ? [
          a,
          ...actionsOf(a.sequence),
          ...actionsOf(a.then),
          ...actionsOf(a.else),
          ...actionsOf(a.default),
          ...actionsOf(a.parallel),
          ...[...asList(a.choose), a.repeat].flatMap((c) => actionsOf(c?.sequence)),
        ]
      : [],
  );

/** Identifiants d'une cible : un seul, une liste, ou un texte séparé par des virgules. */
const idsOf = (v: unknown): string[] => asList(v).flatMap((x) => String(x).split(",")).map((x) => x.trim()).filter(Boolean);

/**
 * L'action vise-t-elle ce robot ? Deux robots dans une automatisation (« si celui du bas est
 * rentré, lancer celui du haut ») : elle est liée aux deux, mais n'en fait partir qu'un.
 * Non seulement si toutes ses cibles sont des appareils d'autres robots : cible absente, calculée
 * (modèle), groupe, pièce ou étiquette, la réponse est oui. Même question côté serveur
 * (`targets.action_aims_at`, capteur « Prochain nettoyage »).
 */
export const aimsAt = (hass: HomeAssistant | undefined, device: DeviceInfo) => (action: Record<string, any>): boolean => {
  const parts = [action, action.data, action.target];
  const ids = (key: string) => parts.flatMap((p) => idsOf(p?.[key]));
  if (parts.some((p) => typeof p === "string") || ["area_id", "floor_id", "label_id"].some((key) => ids(key).length)) return true;
  // Action « d'appareil » de HA : son entité est désignée par un identifiant du registre.
  const entities = action.device_id ? [] : ids("entity_id");
  const devices = [...ids("device_id"), ...entities.map((id) => hass?.entities?.[id]?.device_id)];
  const ours = device.device_ids ?? [];
  return !devices.length || !ours.length || devices.some((id) => !id || id.includes("{") || ours.includes(id));
};

/**
 * L'automatisation lance-t-elle un nettoyage ? (Sinon : rappel, notification… pas dans l'Agenda.)
 * Action « d'appareil » de HA (« Laisser … nettoyer ») comprise : elle appelle `vacuum.start`.
 */
const cleansOf = (config: Record<string, any>, aims: (action: Record<string, any>) => boolean): boolean =>
  actionsOf(config.actions ?? config.action).some(
    (a) => (CLEAN_SERVICES.has(a.action ?? a.service) || (a.domain === "vacuum" && a.type === "clean")) && aims(a),
  );

/** Conditions actives qui doivent toutes être vraies : liste du haut et blocs « et » (deux écritures). */
const requiredConditions = (node: unknown): any[] =>
  asList(node).flatMap((c) => {
    if (!c || typeof c !== "object" || c.enabled === false) return [];
    if (c.condition === "and") return requiredConditions(c.conditions);
    if (Array.isArray(c.and)) return requiredConditions(c.and);
    return [c];
  });

/**
 * L'heure `clock` est-elle dans la plage d'une condition horaire (début compris, fin exclue) ?
 * Même règle que HA : fin avant le début, ou égale, la plage passe minuit (« avant 00:00 » seul :
 * toute la journée).
 */
const inWindow = (clock: string, after = "00:00:00", before = "24:00:00"): boolean =>
  after < before ? clock >= after && clock < before : !(clock >= before && clock < after);

/**
 * Prochain départ d'une automatisation (programmation du Planning ou personnalisée dans Home
 * Assistant) qui lance un nettoyage, d'après ses déclencheurs à heure fixe, limités par les
 * conditions horaires obligatoires (jours, plage écrite en clair). Les autres conditions
 * (présence, volet…) ne se prévoient pas : c'est le prochain départ prévu.
 * `undefined` sans heure fixe ou sans nettoyage.
 * @param timeZone fuseau de Home Assistant (celui où l'automatisation se déclenche).
 * @param aims l'action vise-t-elle ce robot ? (voir `aimsAt`)
 */
export const nextFromConfig = (config: Record<string, any>, from = new Date(), timeZone?: string, aims: (action: Record<string, any>) => boolean = () => true): Date | undefined => {
  if (!cleansOf(config, aims)) return undefined;
  const windows = requiredConditions(config.conditions ?? config.condition)
    .filter((c) => c.condition === "time")
    .map((c) => ({ days: weekdaysOf(c.weekday), after: clockOf(c.after), before: clockOf(c.before) }));
  let next: Date | undefined;
  for (const t of asList(config.triggers ?? config.trigger)) {
    if (!t || t.enabled === false || (t.trigger ?? t.platform) !== "time") continue;
    const clocks = asList(t.at)
      .map(clockOf)
      .filter((c): c is string => !!c && windows.every((w) => inWindow(c, w.after, w.before)));
    if (!clocks.length) continue;
    const days = windows.reduce((acc, w) => acc.filter((d) => w.days.includes(d)), weekdaysOf(t.weekday));
    const at = nextAt(
      clocks.map((c) => c.slice(0, 5)),
      days,
      from,
      timeZone,
    );
    if (at && (!next || at < next)) next = at;
  }
  return next;
};

/** Étage exigé par la condition de carte de Dreame Control (« dc:map »), s'il y en a une. */
export const mapOfConfig = (config: Record<string, any>): number | undefined => {
  const cond = requiredConditions(config.conditions ?? config.condition).find((c) => c.alias === "dc:map");
  return cond ? mapOfTemplate(cond.value_template) : undefined;
};
