// Planning : vérification des conditions au moment de partir, après l'attente « maison vide »
// (étape « dc:recheck », copie des conditions) ; retouches faites dans l'éditeur de HA.

import { describe, expect, it } from "vitest";
import { buildConfig, mergeConfig, newSchedule, parseConfig, parseEditable, recheckOutdated, type SimpleSchedule } from "../src/views/automations";

type Config = Record<string, any>;
const targets = { vacuum: "vacuum.robot", suction: "select.robot_suction_level", history: "sensor.robot_history" };
const conditionsOf = (config: Config) => (config.conditions ?? []) as Config[];
const waiting = (patch: Partial<SimpleSchedule> = {}): SimpleSchedule => ({ ...newSchedule(), name: "Matin", mode: "rooms", rooms: [1, 2], mapId: 3, presence: "wait", ...patch });
/** Automatisation enregistrée, telle que HA la garde (la copie d'une condition n'est pas la même). */
const build = (patch?: Partial<SimpleSchedule>): Config => JSON.parse(JSON.stringify(buildConfig(waiting(patch), targets, "a", "R")));
const aliases = (config: Config) => config.actions.map((a: Config) => a.alias);
const recheckOf = (config: Config) => config.actions.find((a: Config) => a.alias === "dc:recheck");
/** Conditions revérifiées (sauf pour un lancement à la main). */
const copiesOf = (config: Config): Config[] => recheckOf(config).conditions[1].conditions;
const again = (config: Config) => copiesOf(config).map((c) => c.alias);
/** Relue puis enregistrée de nouveau par le Planning, avec `patch` changé ici. */
const resave = (config: Config, patch: Partial<SimpleSchedule> = {}): Config => {
  const read = (parseConfig(config) ?? parseEditable(config)?.schedule)!;
  return JSON.parse(JSON.stringify(mergeConfig(config, buildConfig({ ...read, ...patch }, targets, "a", "R"), false)));
};

describe("conditions revérifiées au moment de partir, après l'attente", () => {
  it("étage, « pas deux fois » et conditions ajoutées, juste après l'attente ; pas les jours du déclencheur", () => {
    const config = build({ notToday: true, triggers: [{ kind: "away", minutes: 10 }], conditions: [{ kind: "time", after: "08:00", before: "12:00" }], suction: "turbo" });
    expect(aliases(config)).toEqual(["dc:wait_away", "dc:recheck", "dc:suction", "dc:clean"]);
    expect(conditionsOf(config).map((c) => c.alias)).toEqual(["dc:not_today", "dc:map", "dc:days", "dc:if:time:0"]);
    expect(again(config)).toEqual(["dc:not_today", "dc:map", "dc:if:time:0"]);
    // « Lancer maintenant » : HA donne { platform: null }, l'étape est passée comme les conditions.
    expect(recheckOf(config)).toMatchObject({ condition: "or", conditions: [{ condition: "template", value_template: "{{ trigger is not defined or trigger.platform is none }}" }, { condition: "and" }] });
  });

  it("rien à revérifier, ou pas d'attente : pas d'étape", () => {
    expect(recheckOf(build({ mode: "all", rooms: [], repeats: 1, mapId: null }))).toBeUndefined();
    expect(recheckOf(build({ presence: "skip", notToday: true }))).toBeUndefined();
  });

  it("relue comme avant ; ancienne programmation sans cette étape : lue, et complétée à l'enregistrement", () => {
    const config = build({ notToday: true });
    const parsed = parseConfig(config)!;
    expect(parsed).toMatchObject({ presence: "wait", waitHours: 2, notToday: true, mapId: 3 });
    const old = { ...config, actions: config.actions.filter((a: any) => a.alias !== "dc:recheck") };
    expect(parseConfig(old)).toEqual(parsed);
    expect(aliases(mergeConfig(old, build({ notToday: true })))).toEqual(["dc:wait_away", "dc:recheck", "dc:clean"]);
  });

  it("copie des conditions réellement écrites : modifiées ou désactivées dans HA, retirées ici", () => {
    const config = build({ notToday: true });
    config.conditions[0] = { ...config.conditions[0], value_template: "{{ is_state('input_boolean.ok', 'on') }}" };
    const merged = mergeConfig(config, build({ notToday: true }));
    expect(recheckOf(merged).conditions[1].conditions[0].value_template).toContain("input_boolean.ok");
    config.conditions[0].enabled = false;
    expect(again(mergeConfig(config, build({ notToday: true })))).toEqual(["dc:map"]);
    expect(again(mergeConfig(config, build({ notToday: false })))).toEqual(["dc:map"]);
    // Étape désactivée dans HA : elle le reste.
    recheckOf(config).enabled = false;
    expect(recheckOf(mergeConfig(config, build({ notToday: true }))).enabled).toBe(false);
  });
});

describe("retouchée dans l'éditeur de HA", () => {
  const VACATION = { condition: "state", entity_id: "input_boolean.vacances", state: "off" };

  it("vérification désactivée : encore lisible ici ; plus d'attente, ce qui y était ajouté reste désactivé", () => {
    const config = build();
    copiesOf(config).push(VACATION);
    recheckOf(config).enabled = false;
    expect(parseEditable(config)?.schedule).toMatchObject({ presence: "wait", mapId: 3 });
    const saved = resave(config, { presence: "any" });
    expect(recheckOf(saved)).toBeUndefined();
    expect(conditionsOf(saved)).toContainEqual({ ...VACATION, enabled: false });
    expect(conditionsOf(saved)).not.toContainEqual(VACATION);
  });

  const numeric = (above: number): Partial<SimpleSchedule> => ({ notToday: true, conditions: [{ kind: "numeric", entity: "sensor.batterie", above, below: null }] });

  it("condition ajoutée à la vérification : dite « ajoutée dans HA », et gardée à sa place", () => {
    const config = build({ notToday: true });
    copiesOf(config).push(VACATION);
    expect(parseConfig(config)).toBeUndefined();
    expect(parseEditable(config)).toMatchObject({ schedule: { notToday: true, mapId: 3 }, foreign: { conditions: [VACATION] } });
    const saved = resave(config, { time: "11:00" });
    expect(copiesOf(saved)).toEqual([...conditionsOf(saved).filter((c) => c.alias !== "dc:days"), VACATION]);
    expect(conditionsOf(saved)).not.toContainEqual(VACATION);
    // Plus rien d'autre à revérifier : elle suffit à garder l'étape.
    const alone = resave(config, { notToday: false, mode: "all", rooms: [], mapId: null });
    expect(aliases(alone)).toEqual(["dc:wait_away", "dc:recheck", "dc:clean"]);
    expect(copiesOf(alone)).toEqual([VACATION]);
  });

  it("plus d'attente : la condition ajoutée rejoint celles de l'automatisation", () => {
    const config = build();
    copiesOf(config).push(VACATION);
    const saved = resave(config, { presence: "any" });
    expect(recheckOf(saved)).toBeUndefined();
    expect(conditionsOf(saved).map((c) => c.alias ?? c.entity_id)).toEqual(["dc:map", "input_boolean.vacances"]);
  });

  it("forme de l'étape changée : personnalisée, jamais réécrite", () => {
    const changes: Array<(step: Config) => void> = [
      (step) => (step.condition = "and"),
      (step) => step.conditions.push(VACATION),
      (step) => (step.conditions[0].value_template = "{{ false }}"),
      (step) => (step.conditions[0].enabled = false),
      (step) => (step.conditions[1].enabled = false),
      (step) => (step.conditions[1].condition = "or"),
      (step) => (step.conditions = ["{{ false }}"]),
      (step) => (step.continue_on_error = true),
    ];
    for (const change of changes) {
      const config = build();
      change(recheckOf(config));
      expect(parseConfig(config) ?? parseEditable(config)).toBeUndefined();
    }
    // Étape ou blocs réactivés dans HA (« enabled: true ») : toujours la même.
    const config = build();
    for (const part of [recheckOf(config), ...recheckOf(config).conditions]) part.enabled = true;
    expect(parseConfig(config)).toBeDefined();
  });

  it("condition désactivée, modifiée ou retirée en tête : la vérification ne suit plus, à réenregistrer", () => {
    const edits: Array<(config: Config) => void> = [
      (config) => (conditionsOf(config)[0].enabled = false),
      (config) => (conditionsOf(config).find((c) => c.alias === "dc:if:numeric:0")!.above = 20),
      (config) => config.conditions.shift(),
      // Programmation d'avant cette vérification.
      (config) => (config.actions = config.actions.filter((a: Config) => a.alias !== "dc:recheck")),
    ];
    for (const edit of edits) {
      const config = build(numeric(50));
      expect(recheckOutdated(config)).toBe(false);
      edit(config);
      expect(recheckOutdated(config)).toBe(true);
      expect(recheckOutdated(resave(config))).toBe(false);
    }
  });

  it("rien à signaler : clés dans un autre ordre, réactivée, ajout à part, étape ou attente désactivée, pas d'attente", () => {
    const same: Array<(config: Config) => void> = [
      (config) => (config.conditions = conditionsOf(config).map((c) => Object.fromEntries(Object.entries(c).reverse()))),
      (config) => (conditionsOf(config)[0].enabled = true),
      (config) => conditionsOf(config).push(VACATION),
      (config) => copiesOf(config).push(VACATION),
      (config) => {
        recheckOf(config).enabled = false;
        conditionsOf(config)[0].enabled = false;
      },
      (config) => {
        config.actions = config.actions.filter((a: Config) => a.alias !== "dc:recheck");
        config.actions[0].enabled = false;
      },
      (config) => (config.actions = config.actions.filter((a: Config) => a.alias === "dc:clean")),
    ];
    for (const edit of same) {
      const config = build(numeric(50));
      edit(config);
      expect(recheckOutdated(config)).toBe(false);
    }
    expect(recheckOutdated(undefined)).toBe(false);
  });

  it("copie désactivée dans la vérification seulement : un choix, gardé ; pas pour une autre condition du même rang", () => {
    const config = build(numeric(50));
    for (const c of copiesOf(config)) if (c.alias !== "dc:map") c.enabled = false;
    expect(recheckOutdated(config)).toBe(false);
    const off = (saved: Config) => copiesOf(saved).filter((c) => c.enabled === false).map((c) => c.alias);
    expect(off(resave(config, { time: "11:00" }))).toEqual(["dc:not_today", "dc:if:numeric:0"]);
    expect(off(resave(config, { conditions: [{ kind: "numeric", entity: "sensor.pluie", above: null, below: 1 }] }))).toEqual(["dc:not_today"]);
  });
});
