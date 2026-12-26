// Programmation modifiée ici et ailleurs pendant l'édition : les deux modifications sont réunies
// si elles ne touchent pas les mêmes champs, refusées sinon.

import { describe, expect, it } from "vitest";
import { newSchedule, type SimpleSchedule } from "../src/views/automations";
import { mergeSchedules } from "../src/views/schedule-merge";

const opened = (): SimpleSchedule => ({
  ...newSchedule(),
  name: "Matin",
  mode: "rooms",
  rooms: [1, 2],
  mapId: 3,
  suction: "standard",
  settings: { cleaning_mode: "sweeping", carpet_boost: true },
});

/** Une autre valeur pour chaque champ de la programmation. */
const OTHER: SimpleSchedule = {
  name: "Soir",
  time: "18:00",
  timeEnabled: false,
  extraTimes: ["20:00"],
  triggers: [{ kind: "state", entity: "light.salon", to: "off", minutes: 0 }],
  conditions: [{ kind: "time", after: "08:00", before: "20:00" }],
  days: [5, 6],
  mode: "zone",
  rooms: [4],
  zones: [[0, 0, 1000, 1000]],
  namedZones: ["Canapé"],
  repeats: 2,
  suction: "turbo",
  presence: "wait",
  presenceEntities: ["person.a"],
  waitHours: 6,
  notToday: true,
  mapId: 4,
  settings: { cleaning_mode: "mopping" },
};

describe("réunion de deux modifications d'une programmation", () => {
  it("chaque champ changé d'un seul côté est gardé, quel que soit le côté", () => {
    expect(Object.keys(OTHER).sort()).toEqual(Object.keys(newSchedule()).sort());
    for (const key of Object.keys(OTHER) as Array<keyof SimpleSchedule>) {
      const changed = { ...opened(), [key]: OTHER[key] };
      expect(mergeSchedules(opened(), changed, opened()), `ici : ${key}`).toEqual(changed);
      expect(mergeSchedules(opened(), opened(), changed), `ailleurs : ${key}`).toEqual(changed);
    }
  });

  it("champs différents : les deux modifications sont gardées", () => {
    const merged = mergeSchedules(opened(), { ...opened(), time: "11:00", rooms: [1] }, { ...opened(), days: [5], notToday: true, suction: "turbo" });
    expect(merged).toEqual({ ...opened(), time: "11:00", rooms: [1], days: [5], notToday: true, suction: "turbo" });
  });

  it("même champ : refusé si les valeurs diffèrent, accepté si le même changement a été fait", () => {
    expect(mergeSchedules(opened(), { ...opened(), time: "11:00" }, { ...opened(), time: "12:00" })).toBeUndefined();
    expect(mergeSchedules(opened(), { ...opened(), time: "11:00" }, { ...opened(), time: "11:00" })).toEqual({ ...opened(), time: "11:00" });
  });

  it("champs qui se décident ensemble : pièces et étage, heure et déclencheurs, présence et délai", () => {
    expect(mergeSchedules(opened(), { ...opened(), rooms: [1] }, { ...opened(), rooms: [7], mapId: 4 })).toBeUndefined();
    expect(mergeSchedules(opened(), { ...opened(), repeats: 2 }, { ...opened(), mode: "all", rooms: [], mapId: null })).toBeUndefined();
    // L'heure coupée d'un côté, le dernier déclencheur retiré de l'autre : plus rien ne la ferait partir.
    const both: SimpleSchedule = { ...opened(), triggers: [{ kind: "away", minutes: 10 }] };
    expect(mergeSchedules(both, { ...both, timeEnabled: false }, { ...both, triggers: [] })).toBeUndefined();
    expect(mergeSchedules(opened(), { ...opened(), presence: "skip" }, { ...opened(), presence: "wait", waitHours: 4 })).toBeUndefined();
  });

  it("réglages du robot comparés un par un (choisi, retiré, changé)", () => {
    const mine = { ...opened(), settings: { carpet_boost: true, water_volume: "low" } }; // cleaning_mode retiré, water_volume ajouté
    const theirs = { ...opened(), settings: { cleaning_mode: "sweeping", carpet_boost: false } };
    expect(mergeSchedules(opened(), mine, theirs)!.settings).toEqual({ carpet_boost: false, water_volume: "low" });
    // Retiré ici, changé là-bas : contradiction.
    expect(mergeSchedules(opened(), mine, { ...opened(), settings: { cleaning_mode: "mopping", carpet_boost: true } })).toBeUndefined();
  });

  it("les programmations reçues ne sont pas modifiées", () => {
    const [was, mine, theirs] = [opened(), { ...opened(), settings: {} }, { ...opened(), time: "12:00" }];
    const before = JSON.stringify([was, mine, theirs]);
    mergeSchedules(was, mine, theirs);
    expect(JSON.stringify([was, mine, theirs])).toBe(before);
  });
});
