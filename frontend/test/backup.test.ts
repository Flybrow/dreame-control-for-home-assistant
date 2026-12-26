// Règles de l'import d'une sauvegarde : ce qui est écrit dans HA et sur le robot.

import { describe, expect, it } from "vitest";
import { buildConfig, mergeConfig, newAutomationId, newSchedule, parseEditable, type SimpleSchedule } from "../src/views/automations";
import {
  foreignAutomationIds,
  importablesOf,
  isOtherRobot,
  keepOption,
  losesTouches,
  planImport,
  signature,
  zonesBlocked,
  zonesFloor,
  type ExistingAutomation,
} from "../src/views/backup-rules";

// Cas réel : carte en direct 17, étage enregistré 3 ; le robot ne connaît que l'étage 3.
const live = { mapId: 17, floorId: 3 };
const floors = [3];
const robot = { entry_id: "e1", name: "Robot" };
const targets = { vacuum: "vacuum.robot" };

const schedule = (over: Partial<SimpleSchedule> = {}): SimpleSchedule => ({ ...newSchedule(), time: "10:00", ...over });
const config = (s: SimpleSchedule, id: string) => buildConfig(s, targets, id, "R");
/** Robot sans réglage applicable par une programmation. */
const NO_SETTINGS = { selects: {}, switches: [] };

describe("isOtherRobot", () => {
  it("identifiant d'origine : comparaison exacte", () => {
    expect(isOtherRobot({ entry_id: "e1", device: "Autre nom" }, robot)).toBe(false);
    expect(isOtherRobot({ entry_id: "e2", device: "Robot" }, robot)).toBe(true);
  });

  it("ancien fichier sans identifiant : autre nom = autre robot", () => {
    expect(isOtherRobot({ device: "Robot" }, robot)).toBe(false);
    expect(isOtherRobot({ device: "Robot étage" }, robot)).toBe(true);
  });
});

describe("zonesFloor / zonesBlocked", () => {
  it("étage du fichier = étage affiché : annoncé tel quel, non bloqué", () => {
    expect(zonesFloor(3, live, floors)).toBe(3);
    expect(zonesBlocked({ entry_id: "e1", device: "Robot", map_id: 3 }, robot, live, floors)).toBeUndefined();
  });

  it("fichier de la v1.0.0 (carte en direct, inconnue comme étage) : rapporté à l'étage affiché", () => {
    expect(zonesFloor(17, live, floors)).toBe(3);
    expect(zonesBlocked({ entry_id: "e1", device: "Robot", map_id: 17 }, robot, live, floors)).toBeUndefined();
  });

  it("autre étage connu : annoncé tel quel (le serveur refuse) et bloqué", () => {
    expect(zonesFloor(5, live, [3, 5])).toBe(5);
    expect(zonesBlocked({ entry_id: "e1", device: "Robot", map_id: 5 }, robot, live, [3, 5])).toBe("import_zones_other_map");
  });

  it("jamais l'étage affiché à la place de celui du fichier quand ce dernier est un vrai étage", () => {
    // Autre étage dont l'identifiant vaut justement la carte en direct affichée.
    expect(zonesFloor(17, live, [3, 17])).toBe(17);
    expect(zonesBlocked({ entry_id: "e1", device: "Robot", map_id: 17 }, robot, live, [3, 17])).toBe("import_zones_other_map");
  });

  it("carte pas encore chargée : l'étage du fichier, que le serveur vérifie", () => {
    expect(zonesFloor(3, undefined, floors)).toBe(3);
  });

  it("ancienne sauvegarde sans étage (confirmée par l'utilisateur) : étage affiché", () => {
    expect(zonesFloor(null, live, floors)).toBe(3);
    expect(zonesFloor(undefined, undefined, floors)).toBeUndefined();
  });

  it("autre robot, y compris un ancien fichier sans identifiant : zones et historique bloqués", () => {
    expect(zonesBlocked({ entry_id: "e2", device: "Robot", map_id: 3 }, robot, live, floors)).toBe("import_zones_other_robot");
    expect(zonesBlocked({ device: "Robot étage", map_id: 3 }, robot, live, floors)).toBe("import_zones_other_robot");
  });
});

describe("keepOption", () => {
  it("garde une puissance connue du robot, écarte une inconnue", () => {
    expect(keepOption("turbo", ["quiet", "turbo"])).toBe("turbo");
    expect(keepOption("max_plus", ["quiet", "turbo"])).toBeNull();
  });

  it("options inconnues (robot hors ligne) : rien n'est effacé", () => {
    expect(keepOption("turbo", [])).toBe("turbo");
    expect(keepOption(null, [])).toBeNull();
  });
});

describe("importablesOf", () => {
  it("ne garde que les programmations relisibles à identifiant sûr", () => {
    const ok = config(schedule(), "dreame_control_a");
    const bad = { ...config(schedule(), "x"), id: "../../services/x" };
    expect(importablesOf([ok, bad, null, 42, { id: "y" }]).map((i) => i.id)).toEqual(["dreame_control_a"]);
  });
});

describe("textes venus du fichier", () => {
  const robotTargets = { vacuum: "vacuum.robot", suction: "select.s", selects: { cleaning_mode: "select.m", water_volume: "select.w" }, switches: { carpet_boost: "switch.c" } };

  it("un modèle de Home Assistant, où qu'il soit : programmation refusée (il serait exécuté à chaque départ)", () => {
    const hide = (text: string): SimpleSchedule[] => [
      schedule({ name: text }),
      schedule({ suction: text }),
      schedule({ settings: { cleaning_mode: text } }),
      schedule({ mode: "named", namedZones: ["Cuisine", text], mapId: 3 }),
      schedule({ triggers: [{ kind: "state", entity: "sensor.a", to: text, minutes: 0 }] }),
      schedule({ conditions: [{ kind: "state", entity: "sensor.a", state: text, not: true }] }),
    ];
    const importable = (s: SimpleSchedule) => importablesOf([buildConfig(s, robotTargets, "dreame_control_a", "R")]).length;
    for (const text of ["{{ states('sensor.a') }}", "{% for a in range(9) %}{% endfor %}", "a {# b #}"]) {
      expect(hide(text).map(importable), text).toEqual([0, 0, 0, 0, 0, 0]);
    }
    // Accolades ordinaires, et modèles écrits par l'interface (étage, présence, « pas deux fois ») : acceptés.
    expect(hide("Étage {1}").map(importable)).toEqual([1, 1, 1, 1, 1, 1]);
    const all = schedule({ presence: "skip", presenceEntities: ["person.a"], notToday: true, mode: "rooms", rooms: [1], mapId: 3 });
    expect(importablesOf([buildConfig(all, { ...robotTargets, history: "sensor.h" }, "dreame_control_a", "R")])).toHaveLength(1);
  });

  it("réglage du robot : gardé s'il fait partie de ses choix, ou s'ils ne sont pas connus ; sinon retiré, et signalé", () => {
    const base = { otherRobot: false, existing: [], suctions: [], live, knownFloors: floors, newId: () => "dreame_control_new" };
    const plan = (settings: SimpleSchedule["settings"], robotSettings: { selects: Record<string, string[]>; switches: string[] }) => {
      const [step] = planImport([{ id: "dreame_control_a", schedule: schedule({ settings }) }], { ...base, settings: robotSettings });
      return step.action === "save" ? [step.schedule.settings, step.dropped] : step;
    };
    const robotSettings = { selects: { cleaning_mode: ["sweeping", "mopping"], water_volume: [] }, switches: ["carpet_boost"] };
    const known = { cleaning_mode: "mopping", water_volume: "high", carpet_boost: true };
    expect(plan(known, robotSettings)).toEqual([known, false]);
    expect(plan({ cleaning_mode: "autre", mop_wash_frequency: "x", otter: false }, robotSettings)).toEqual([{}, true]);
  });
});

describe("programmation complétée dans l'éditeur de Home Assistant", () => {
  const holidays = { condition: "state", entity_id: "input_boolean.vacances", state: "off" };
  const original = config(schedule({ presence: "skip", mode: "rooms", rooms: [2], mapId: 3 }), "dreame_control_a") as any;
  const completed = { ...original, conditions: [...original.conditions, holidays] };

  it("relue sans ses ajouts ; encore dans HA : fusionnée avec elle, jamais prise pour « personnalisée »", () => {
    const [item] = importablesOf([completed]);
    expect(item.schedule).toMatchObject({ mode: "rooms", rooms: [2], presence: "skip" });
    const current: ExistingAutomation = { id: "dreame_control_a", editable: parseEditable(completed), config: completed };
    const opts = { otherRobot: false, suctions: [], settings: NO_SETTINGS, live, knownFloors: floors, newId: () => "dreame_control_new" };
    expect(planImport([item], { ...opts, existing: [current] })).toEqual([{ action: "save", id: "dreame_control_a", schedule: item.schedule, current, dropped: false }]);
    // Recréée sous un autre identifiant, avec un ajout : la recopier la ferait partir malgré cet ajout.
    expect(planImport([item], { ...opts, existing: [{ ...current, id: "autre" }] })).toEqual([{ action: "skip", reason: "duplicate" }]);
  });

  it("retouche du fichier absente de l'automatisation enregistrée : repérée", () => {
    const edit = (list: "conditions" | "actions", alias: string, change: Record<string, unknown>) => ({
      ...original,
      [list]: original[list].map((x: any) => (x.alias === alias ? { ...x, ...change } : x)),
    });
    const clean = original.actions.find((a: any) => a.alias === "dc:clean");
    const waiting = config(schedule({ presence: "wait" }), "dreame_control_a") as any;
    /** Programmation qui attend, sa vérification d'après l'attente retouchée dans HA. */
    const rechecked = (change: (again: any[]) => any[]) => {
      const edited = structuredClone(config(schedule({ presence: "wait", mode: "rooms", rooms: [2], mapId: 3 }), "dreame_control_a")) as any;
      const again = edited.actions.find((a: any) => a.alias === "dc:recheck").conditions[1];
      again.conditions = change(again.conditions);
      return edited;
    };
    const versions = [
      completed,
      { ...original, triggers: [...original.triggers, { trigger: "state", entity_id: "input_button.menage" }] },
      edit("conditions", "dc:away", { below: 2 }),
      edit("conditions", "dc:away", { enabled: false }),
      edit("actions", "dc:clean", { data: { ...clean.data, suction_level: 3 } }),
      { ...waiting, actions: waiting.actions.map((a: any) => (a.alias === "dc:wait_away" ? { ...a, wait_template: "{{ is_state('person.a', 'not_home') }}" } : a)) },
      rechecked((conditions) => conditions.map((c) => ({ ...c, enabled: false }))),
      rechecked((conditions) => [...conditions, holidays]),
    ];
    for (const [i, version] of versions.entries()) {
      const rebuilt = config(importablesOf([version])[0].schedule, "dreame_control_a");
      expect(losesTouches(version, rebuilt), `version ${i}`).toBe(true);
      // Toujours dans HA telle quelle : tout est gardé par la fusion.
      expect(losesTouches(version, mergeConfig(version, rebuilt, true)), `version ${i}`).toBe(false);
    }
    expect(losesTouches(original, original)).toBe(false);
  });
});

describe("planImport", () => {
  const rooms = schedule({ mode: "rooms", rooms: [1, 2], mapId: 3 });
  const full = schedule({ time: "08:00" });
  let n = 0;
  const base = { suctions: [] as string[], settings: NO_SETTINGS, live, knownFloors: floors, newId: () => `dreame_control_new${n++}` };

  it("autre robot : seuls les nettoyages complets, avec un nouvel identifiant", () => {
    const steps = planImport(
      [
        { id: "a", schedule: rooms },
        { id: "b", schedule: schedule({ mode: "zone", zones: [[0, 0, 1, 1]], mapId: 3 }) },
        { id: "c", schedule: full },
      ],
      { ...base, otherRobot: true, existing: [] },
    );
    expect(steps.map((s) => (s.action === "skip" ? s.reason : "save"))).toEqual(["other_robot_rooms", "other_robot_rooms", "save"]);
    const saved = steps[2] as Extract<(typeof steps)[number], { action: "save" }>;
    expect(saved.id).not.toBe("c");
    expect(saved.schedule.mapId).toBeNull();
  });

  it("même robot, absente de HA : identifiant d'une programmation de Dreame Control gardé ; autre identifiant (automatisation de l'utilisateur possible, entité masquée) : nouvel identifiant", () => {
    const steps = planImport(
      [
        { id: "dreame_control_abc", schedule: full },
        { id: "1712345678901", schedule: rooms },
      ],
      { ...base, otherRobot: false, existing: [] },
    );
    const saved = steps as Array<Extract<(typeof steps)[number], { action: "save" }>>;
    expect(saved.map((s) => s.action)).toEqual(["save", "save"]);
    expect(saved[0].id).toBe("dreame_control_abc");
    expect(saved[1].id).not.toBe("1712345678901");
    expect(saved[1].id.startsWith("dreame_control_")).toBe(true);
  });

  it("autre robot : déjà présent à l'identique = doublon", () => {
    const existing: ExistingAutomation[] = [{ id: "z", simple: { ...full, mapId: null } }];
    const steps = planImport([{ id: "c", schedule: full }], { ...base, otherRobot: true, existing });
    expect(steps[0]).toEqual({ action: "skip", reason: "duplicate" });
  });

  it("même robot : même identifiant, fusion avec l'existante", () => {
    const current: ExistingAutomation = { id: "a", simple: rooms, config: config(rooms, "a") };
    const steps = planImport([{ id: "a", schedule: rooms }], { ...base, otherRobot: false, existing: [current] });
    expect(steps[0]).toMatchObject({ action: "save", id: "a", current });
  });

  it("même robot : identifiant disparu de HA mais programmation recréée à l'identique = doublon", () => {
    const existing: ExistingAutomation[] = [{ id: "recree", simple: rooms }];
    const steps = planImport([{ id: "a", schedule: rooms }], { ...base, otherRobot: false, existing });
    expect(steps[0]).toEqual({ action: "skip", reason: "duplicate" });
  });

  it("même robot : automatisation devenue « avancée » non touchée", () => {
    const steps = planImport([{ id: "a", schedule: rooms }], { ...base, otherRobot: false, existing: [{ id: "a", config: {} }] });
    expect(steps[0]).toEqual({ action: "skip", reason: "advanced" });
  });

  it("même robot : étage de la v1.0.0 corrigé, puissance inconnue écartée", () => {
    const old = schedule({ mode: "rooms", rooms: [1], mapId: 17, suction: "max_plus" });
    const [step] = planImport([{ id: "a", schedule: old }], { ...base, suctions: ["quiet"], otherRobot: false, existing: [] });
    expect(step).toMatchObject({ action: "save", schedule: { mapId: 3, suction: null }, dropped: true });
  });

  it("deux programmations identiques dans le fichier : la seconde est un doublon", () => {
    const steps = planImport(
      [
        { id: "a", schedule: full },
        { id: "b", schedule: full },
      ],
      { ...base, otherRobot: false, existing: [] },
    );
    expect(steps.map((s) => s.action)).toEqual(["save", "skip"]);
  });
});

describe("signature", () => {
  it("ignore les secondes de l'heure", () => {
    expect(signature(schedule({ time: "10:00:30" }))).toBe(signature(schedule({ time: "10:00" })));
  });

  it("puissance, passages, présence ou « pas deux fois » différents : pas un doublon", () => {
    const base = signature(schedule({}));
    expect(signature(schedule({ suction: "turbo" }))).not.toBe(signature(schedule({ suction: "quiet" })));
    expect(signature(schedule({ mode: "rooms", rooms: [1], repeats: 2 }))).not.toBe(signature(schedule({ mode: "rooms", rooms: [1], repeats: 1 })));
    expect(signature(schedule({ presence: "skip" }))).not.toBe(base);
    expect(signature(schedule({ presence: "wait", waitHours: 4 }))).not.toBe(signature(schedule({ presence: "wait", waitHours: 2 })));
    expect(signature(schedule({ notToday: true }))).not.toBe(base);
    // Le nom ne compte pas : même programmation renommée = doublon.
    expect(signature(schedule({ name: "Autre" }))).toBe(base);
  });

  it("zones nommées ou entités de présence différentes : pas un doublon (sinon jamais restaurée)", () => {
    expect(signature(schedule({ mode: "named", namedZones: ["Cuisine"] }))).not.toBe(signature(schedule({ mode: "named", namedZones: ["Salon"] })));
    expect(signature(schedule({ presence: "skip", presenceEntities: ["person.a"] }))).not.toBe(
      signature(schedule({ presence: "skip", presenceEntities: ["person.b"] })),
    );
    expect(signature(schedule({ presence: "skip", presenceEntities: null }))).not.toBe(signature(schedule({ presence: "skip", presenceEntities: ["person.a"] })));
    // Même ensemble dans un autre ordre : doublon.
    expect(signature(schedule({ mode: "named", namedZones: ["A", "B"] }))).toBe(signature(schedule({ mode: "named", namedZones: ["B", "A"] })));
    expect(signature(schedule({ presence: "skip", presenceEntities: ["person.a", "person.b"] }))).toBe(
      signature(schedule({ presence: "skip", presenceEntities: ["person.b", "person.a"] })),
    );
  });

  // Prise pour un doublon, une programmation n'est jamais restaurée.
  it.each<[string, Partial<SimpleSchedule>]>([
    ["jours", { days: [5, 6] }],
    ["autres heures", { extraTimes: ["18:00"] }],
    ["heure désactivée", { timeEnabled: false }],
    ["étage", { mapId: 4 }],
    ["réglages du robot", { settings: { cleaning_mode: "mopping" } }],
    ["autres déclencheurs", { triggers: [{ kind: "state", entity: "binary_sensor.porte", to: "off", minutes: 5 }] }],
    ["conditions", { conditions: [{ kind: "workday", entity: "binary_sensor.jour_ouvre" }] }],
  ])("programmations qui ne diffèrent que par : %s — pas un doublon", (_what, over) => {
    expect(signature(schedule(over))).not.toBe(signature(schedule()));
  });
});

describe("newAutomationId", () => {
  it("deux identifiants créés d'affilée sont distincts (import de plusieurs programmations)", () => {
    const ids = new Set(Array.from({ length: 50 }, () => newAutomationId()));
    expect(ids.size).toBe(50);
  });
});

describe("même robot reconnu après réinstallation (identifiant stable)", () => {
  it("robot_id prioritaire sur entry_id : réinstallé = même robot", () => {
    const current = { robot_id: "abcd1234abcd1234", entry_id: "nouvel_entry", name: "Robot" };
    expect(isOtherRobot({ robot_id: "abcd1234abcd1234", entry_id: "ancien_entry", device: "Robot" }, current)).toBe(false);
    expect(isOtherRobot({ robot_id: "ffff0000ffff0000", entry_id: "nouvel_entry", device: "Robot" }, current)).toBe(true);
  });

  it("sans robot_id d'un côté : retour à entry_id puis au nom", () => {
    expect(isOtherRobot({ entry_id: "e1", device: "X" }, { robot_id: "abcd", entry_id: "e1", name: "Robot" })).toBe(false);
    expect(isOtherRobot({ robot_id: "abcd", device: "Robot" }, { entry_id: "e1", name: "Robot" })).toBe(false);
  });
});

describe("import : automatisation de HA hors de la liste du robot", () => {
  let n = 0;
  const base = { otherRobot: false, existing: [] as ExistingAutomation[], suctions: [] as string[], settings: NO_SETTINGS, live, knownFloors: floors, newId: () => `dreame_control_x${n++}` };

  it("identifiant présent dans HA mais pas pour ce robot : jamais écrasé", () => {
    const foreign = foreignAutomationIds(
      { "automation.a": { attributes: { id: "a" } }, "automation.b": { attributes: { id: "b" } }, "light.x": { attributes: { id: "c" } } },
      [{ id: "b" }],
    );
    expect([...foreign]).toEqual(["a"]);
    const steps = planImport([{ id: "a", schedule: schedule() }], { ...base, foreignIds: foreign });
    expect(steps).toEqual([{ action: "skip", reason: "foreign" }]);
  });

  it("identifiant inconnu de HA : recréé normalement", () => {
    const steps = planImport([{ id: "z", schedule: schedule() }], { ...base, foreignIds: new Set(["a"]) });
    expect(steps[0].action).toBe("save");
  });
});

describe("importablesOf : fichier malformé", () => {
  it("formes inattendues ignorées sans planter", () => {
    const good = config(schedule(), "ok");
    const items = importablesOf([
      good,
      { ...good, id: "cond_null", conditions: [null] },
      { ...good, id: "cond_obj", conditions: "pas une liste" },
      null,
      42,
    ]);
    expect(items.map((i) => i.id)).toEqual(["ok"]);
  });
});
