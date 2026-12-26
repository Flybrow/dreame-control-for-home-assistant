// Programmation modifiée à la fois ici et ailleurs (autre écran, éditeur de HA) pendant
// l'édition : les deux modifications sont réunies si elles ne touchent pas les mêmes champs.

import type { SimpleSchedule } from "./automation-model";

type Field = keyof SimpleSchedule;

/**
 * Champs qui se décident ensemble : prendre les pièces d'un côté et leur étage de l'autre, ou
 * l'heure coupée ici et le déclencheur retiré là-bas, donnerait une programmation que personne
 * n'a voulue. Les autres champs se comparent seuls, les réglages du robot un par un.
 */
const TOGETHER: ReadonlyArray<readonly Field[]> = [
  ["timeEnabled", "time", "extraTimes", "triggers"],
  ["mode", "rooms", "zones", "namedZones", "repeats", "mapId"],
  ["presence", "presenceEntities", "waitHours"],
];

const groupsOf = (s: SimpleSchedule): ReadonlyArray<readonly Field[]> => {
  const alone = (Object.keys(s) as Field[]).filter((key) => key !== "settings" && !TOGETHER.some((group) => group.includes(key)));
  return [...TOGETHER, ...alone.map((key) => [key])];
};

export const same = (a: unknown, b: unknown) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

/** Côté dont la valeur est gardée ; conflit si elle a changé des deux côtés, autrement. */
const sideOf = (opened: unknown, mine: unknown, theirs: unknown): "mine" | "theirs" | "conflict" =>
  same(opened, mine) ? "theirs" : same(opened, theirs) || same(mine, theirs) ? "mine" : "conflict";

/**
 * @param opened programmation telle qu'elle était à l'ouverture de l'éditeur
 * @param mine la même, modifiée ici
 * @param theirs la même, telle qu'elle est maintenant dans Home Assistant
 * @returns les deux modifications réunies ; undefined si elles se contredisent.
 */
export const mergeSchedules = (opened: SimpleSchedule, mine: SimpleSchedule, theirs: SimpleSchedule): SimpleSchedule | undefined => {
  const out: SimpleSchedule = { ...theirs, settings: { ...theirs.settings } };
  for (const group of groupsOf(opened)) {
    const values = (s: SimpleSchedule) => group.map((key) => s[key]);
    const side = sideOf(values(opened), values(mine), values(theirs));
    if (side === "conflict") return undefined;
    if (side === "mine") for (const key of group) Object.assign(out, { [key]: mine[key] });
  }
  for (const key of Object.keys({ ...opened.settings, ...mine.settings })) {
    const side = sideOf(opened.settings[key], mine.settings[key], theirs.settings[key]);
    if (side === "conflict") return undefined;
    if (side === "theirs") continue;
    if (key in mine.settings) out.settings[key] = mine.settings[key];
    else delete out.settings[key];
  }
  return out;
};
