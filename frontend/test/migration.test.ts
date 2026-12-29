// Bascule depuis Dreame Vacuum : automatisations qui visent les anciens identifiants Dreame Control.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  affectedAutomations,
  clearPendingFix,
  doneRenames,
  isDismissedRepair,
  loadPendingFix,
  mergeFixes,
  migrateConfig,
  migrationContext,
  migrationState,
  renamesDone,
  repairKeys,
  retargetAutomation,
  retargetConfig,
  saveDismissedRepair,
  savePendingFix,
  sourceRefsOf,
} from "../src/views/migration-rules";

const renames = [
  { from: "vacuum.robot_2", to: "vacuum.robot" },
  { from: "sensor.robot_cleaning_history_2", to: "sensor.robot_cleaning_history" },
];

/** Renommages seuls : ni action ni appareil Dreame Vacuum à corriger. */
const only = migrationContext({ renames, robotEntities: [] });

const schedule = () => ({
  id: "dreame_control_abc",
  alias: "Cuisine",
  description: "Gardée",
  conditions: [
    { alias: "dc:map", condition: "template", value_template: "{{ state_attr('vacuum.robot_2', 'selected_map_id') | int(-1) == 3 }}" },
    { alias: "dc:not_today", condition: "template", value_template: "{{ states('sensor.robot_cleaning_history_2') }}" },
  ],
  actions: [{ alias: "dc:clean", action: "dreame_control.vacuum_clean_segment", target: { entity_id: "vacuum.robot_2" }, data: { segments: [1] } }],
});

describe("retargetConfig", () => {
  it("réécrit cibles et modèles, garde tout le reste", () => {
    const { config, changed } = retargetConfig(schedule(), renames);
    expect(changed).toBe(true);
    expect(config.actions[0].target.entity_id).toBe("vacuum.robot");
    expect(config.conditions[0].value_template).toBe("{{ state_attr('vacuum.robot', 'selected_map_id') | int(-1) == 3 }}");
    expect(config.conditions[1].value_template).toContain("sensor.robot_cleaning_history'");
    expect(config.description).toBe("Gardée");
    expect(config.actions[0].data).toEqual({ segments: [1] });
  });

  it("identifiant entier seulement : « vacuum.robot_22 » et « xvacuum.robot_2 » ne sont pas touchés", () => {
    const { config, changed } = retargetConfig({ a: "vacuum.robot_22", b: "my.xvacuum.robot_2", c: ["vacuum.robot_2"] }, renames);
    expect(changed).toBe(true);
    expect(config).toEqual({ a: "vacuum.robot_22", b: "my.xvacuum.robot_2", c: ["vacuum.robot"] });
  });

  it("modèles « states.domaine.objet » et states('…') réécrits aussi", () => {
    const { config } = retargetConfig(
      {
        a: "{{ states.vacuum.robot_2.state }}",
        b: "{{ states('vacuum.robot_2') }}",
        c: "{{ states['vacuum.robot_2'].state }}",
        d: "{{ states.vacuum.robot_20.state }}",
        e: "{{ mystates.vacuum.robot_2 }}",
      },
      renames,
    );
    expect(config).toEqual({
      a: "{{ states.vacuum.robot.state }}",
      b: "{{ states('vacuum.robot') }}",
      c: "{{ states['vacuum.robot'].state }}",
      // Identifiant plus long au même préfixe, ou « states » qui n'est pas un mot entier : intacts.
      d: "{{ states.vacuum.robot_20.state }}",
      e: "{{ mystates.vacuum.robot_2 }}",
    });
  });

  it("une seule passe : un nouvel identifiant n'est jamais réécrit à son tour", () => {
    const chain = [
      { from: "vacuum.a", to: "vacuum.b" },
      { from: "vacuum.b", to: "vacuum.c" },
    ];
    expect(retargetConfig({ x: "vacuum.a and vacuum.b" }, chain).config).toEqual({ x: "vacuum.b and vacuum.c" });
  });

  it("rien à réécrire : même objet, changed = false", () => {
    const original = { target: { entity_id: "vacuum.other" } };
    const res = retargetConfig(original, renames);
    expect(res.changed).toBe(false);
    expect(res.config).toBe(original);
  });
});

describe("affectedAutomations", () => {
  it("programmation de Dreame Control : à réécrire ; sans lien, ou configuration illisible : ignorée", () => {
    const { editable, todo, manual } = affectedAutomations(
      [
        { id: "dreame_control_a", name: "A", config: schedule() },
        { id: "dreame_control_c", name: "C", config: { target: { entity_id: "vacuum.other" } } },
        { id: "dreame_control_d", name: "D" },
      ],
      only,
    );
    expect(editable.map((a) => a.name)).toEqual(["A"]);
    expect(todo).toEqual([]);
    expect(manual).toEqual([]);
  });

  it("reconnue à son identifiant seul : une automatisation de l'utilisateur où une étape a été copiée du Planning reste la sienne", () => {
    // Étapes copiées dans l'éditeur de HA (il copie aussi leurs repères « dc: »), y compris dans un bloc.
    const copied = { id: "1700000000000", name: "La mienne", config: { ...schedule(), id: "1700000000000" } };
    const nested = {
      id: "1700000000001",
      name: "Imbriquée",
      config: { actions: [{ if: [{ alias: "dc:away", condition: "state" }], then: [{ action: "vacuum.start", target: { entity_id: "vacuum.robot_2" } }] }] },
    };
    const yaml = { name: "En YAML", config: schedule() };
    const { editable, todo } = affectedAutomations([copied, nested, yaml], only);
    expect(editable).toEqual([]);
    expect(todo.map((t) => t.automation.name)).toEqual(["La mienne", "Imbriquée", "En YAML"]);
  });

  it("automatisation de l'utilisateur : jamais réécrite, listée avec les changements à faire", () => {
    const user = {
      id: "user_1",
      name: "Le soir",
      config: {
        triggers: [{ trigger: "event", event_type: "x" }],
        actions: [{ action: "vacuum.start", target: { entity_id: "vacuum.robot_2" } }, { action: "notify.x", data: { message: "{{ states('sensor.robot_cleaning_history_2') }}" } }],
      },
    };
    const { editable, todo, manual } = affectedAutomations([user], only);
    expect(editable).toEqual([]);
    expect(todo.map((t) => t.automation.name)).toEqual(["Le soir"]);
    expect(todo[0].changes).toEqual(["vacuum.robot_2 → vacuum.robot", "{{ states('sensor.robot_cleaning_history_2') }} → {{ states('sensor.robot_cleaning_history') }}"]);
    expect(manual).toEqual([]);
  });
});

describe("doneRenames", () => {
  it("un renommage en échec n'est pas reporté dans les automatisations", () => {
    expect(doneRenames(renames, [{ entity: "vacuum.robot_2" }])).toEqual([renames[1]]);
  });
});

describe("migrationState", () => {
  const base = { busy: false, renames: 3, automationsLoaded: true, automationsError: false };

  it("pas de bascule tant que la liste des automatisations n'est pas chargée", () => {
    expect(migrationState({ ...base, automationsLoaded: false })).toBe("loading");
    expect(migrationState(base)).toBe("ready");
  });

  it("liste illisible : bascule seulement avec une confirmation explicite", () => {
    expect(migrationState({ ...base, automationsLoaded: false, automationsError: true })).toBe("without_automations");
  });

  it("rien à renommer, ou déjà en cours", () => {
    expect(migrationState({ ...base, renames: 0 })).toBe("nothing");
    expect(migrationState({ ...base, busy: true })).toBe("busy");
  });
});

describe("retargetAutomation", () => {
  const config = () => ({ id: "a", actions: [{ target: { entity_id: "vacuum.robot_2" } }] });

  it("réécrite seulement s'il y a quelque chose à changer", async () => {
    const saved: unknown[] = [];
    const api = { get: async () => config(), save: async (_id: string, c: unknown) => saved.push(c) };
    expect(await retargetAutomation("a", only, api)).toBe("updated");
    expect(saved).toHaveLength(1);
    const done = { get: async () => ({ id: "a", actions: [{ target: { entity_id: "vacuum.robot" } }] }), save: async () => saved.push(1) };
    expect(await retargetAutomation("a", only, done)).toBe("unchanged");
    expect(saved).toHaveLength(1);
  });

  it("introuvable dans l'éditeur (404 : YAML / paquet) : à modifier à la main, pas un échec", async () => {
    const api = { get: async () => Promise.reject({ error: "Not found", status_code: 404 }), save: async () => undefined };
    expect(await retargetAutomation("a", only, api)).toBe("manual");
  });

  it("autre erreur de lecture ou d'écriture : échec", async () => {
    const readFails = { get: async () => Promise.reject({ error: "boom", status_code: 500 }), save: async () => undefined };
    expect(await retargetAutomation("a", only, readFails)).toBe("failed");
    const writeFails = { get: async () => config(), save: async () => Promise.reject(new Error("refus")) };
    expect(await retargetAutomation("a", only, writeFails)).toBe("failed");
  });
});

// --- Actions dreame_vacuum.* et appareil Dreame Vacuum (supprimé par la bascule) -------

const services = { vacuum_clean_segment: {}, vacuum_clean_zone: {} };
const ctx = (over: Partial<Parameters<typeof migrationContext>[0]> = {}) =>
  migrationContext({ renames, robotEntities: ["vacuum.robot_2", "select.robot_suction_level_2"], services, source: { deviceIds: ["dv_device"], registryIds: ["dv_reg_vacuum"], otherRobots: false }, ...over });

describe("migrateConfig : actions dreame_vacuum.*", () => {
  const cuisine = (step: Record<string, unknown>) => ({ id: "cuisine", alias: "Cuisine", actions: [step] });

  it("action du robot réécrite en dreame_control.* (mêmes paramètres)", () => {
    const { config, changed, manual } = migrateConfig(
      cuisine({ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" }, data: { segments: [3] } }),
      ctx(),
    );
    expect(changed).toBe(true);
    expect(manual).toBe(false);
    expect(config.actions[0]).toEqual({ action: "dreame_control.vacuum_clean_segment", target: { entity_id: "vacuum.robot" }, data: { segments: [3] } });
  });

  it("ancienne clé « service » et entity_id dans data : réécrites aussi", () => {
    const { config } = migrateConfig(cuisine({ service: "dreame_vacuum.vacuum_clean_zone", data: { entity_id: "vacuum.robot", zone: [[0, 0, 1, 1]] } }), ctx());
    expect(config.actions[0].service).toBe("dreame_control.vacuum_clean_zone");
  });

  it("cible renommée par la bascule (ancien identifiant Dreame Control) : réécrite avec son nouvel identifiant", () => {
    const { config } = migrateConfig(cuisine({ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot_2" } }), ctx());
    expect(config.actions[0]).toEqual({ action: "dreame_control.vacuum_clean_segment", target: { entity_id: "vacuum.robot" } });
  });

  it("autre robot, pièce, appareil, modèle ou action inconnue de Dreame Control : à la main, non réécrite", () => {
    const cases = [
      { action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.autre_robot" } },
      { action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: ["vacuum.robot", "vacuum.autre_robot"] } },
      { action: "dreame_vacuum.vacuum_clean_segment", target: { area_id: "cuisine" } },
      { action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot", device_id: "x" } },
      { action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "{{ robot }}" } },
      { action: "dreame_vacuum.vacuum_clean_segment" },
      { action: "dreame_vacuum.inconnue", target: { entity_id: "vacuum.robot" } },
    ];
    for (const step of cases) {
      const res = migrateConfig(cuisine(step), ctx());
      expect(res.manual).toBe(true);
      expect(res.changed).toBe(false);
    }
  });

  it("sans liste des actions de Dreame Control : rien n'est réécrit à l'aveugle", () => {
    const res = migrateConfig(cuisine({ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" } }), ctx({ services: undefined }));
    expect(res).toMatchObject({ changed: false, manual: true });
  });
});

describe("migrateConfig : appareil et entités Dreame Vacuum (identifiants de registre)", () => {
  it("déclencheur ou action d'appareil Dreame Vacuum : à la main", () => {
    const trigger = { triggers: [{ trigger: "device", device_id: "dv_device", domain: "vacuum", entity_id: "dv_reg_vacuum", type: "docked" }] };
    expect(migrateConfig(trigger, ctx()).manual).toBe(true);
    const action = { actions: [{ device_id: "dc_device", domain: "vacuum", entity_id: "dv_reg_vacuum", type: "clean" }] };
    expect(migrateConfig(action, ctx()).manual).toBe(true);
  });

  it("appareil Dreame Control : rien à signaler", () => {
    const action = { actions: [{ device_id: "dc_device", domain: "vacuum", entity_id: "dc_reg_vacuum", type: "clean" }] };
    expect(migrateConfig(action, ctx())).toMatchObject({ changed: false, manual: false });
  });

  it("registre illisible : toute référence à un appareil est à vérifier", () => {
    const action = { actions: [{ device_id: "dc_device", domain: "vacuum", entity_id: "dc_reg_vacuum", type: "clean" }] };
    expect(migrateConfig(action, ctx({ source: "unknown" })).manual).toBe(true);
  });

  it("sourceRefsOf : appareil et entités Dreame Vacuum de CE robot seulement", () => {
    const refs = sourceRefsOf(
      [
        { id: "r1", entity_id: "vacuum.robot", platform: "dreame_vacuum", device_id: "dv_device" },
        { id: "r2", entity_id: "vacuum.robot_2", platform: "dreame_control", device_id: "dc_device" },
        { id: "r3", entity_id: "vacuum.autre", platform: "dreame_vacuum", device_id: "autre_device" },
      ],
      ["dc_device", "dv_device"],
    );
    // « vacuum.autre » : un autre robot reste sous Dreame Vacuum.
    expect(refs).toEqual({ deviceIds: ["dv_device"], registryIds: ["r1"], otherRobots: true });
  });

  it("ancien identifiant de l'appareil (partagé avant Home Assistant 2026.8, plus aucune entité ne le porte) : l'automatisation qui le cite est signalée", () => {
    const entries = [
      { id: "r1", entity_id: "vacuum.robot", platform: "dreame_vacuum", device_id: "dv_device" },
      { id: "r2", entity_id: "vacuum.robot_2", platform: "dreame_control", device_id: "dc_device" },
    ];
    const source = sourceRefsOf(entries, ["dc_device", "dv_device", "shared_device"]);
    expect(source).toEqual({ deviceIds: ["dv_device", "shared_device"], registryIds: ["r1"], otherRobots: false });
    const old = { id: "1", name: "Ancien appareil", config: { actions: [{ action: "vacuum.start", target: { device_id: "shared_device" } }] } };
    expect(affectedAutomations([old], ctx({ source })).manual).toEqual([old]);
  });
});

describe("affectedAutomations avec le contexte de bascule", () => {
  it("réécrite ET à vérifier : dans les deux listes ; device_id seul : à la main", () => {
    const both = { id: "a", name: "A", config: { actions: [{ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" } }, { device_id: "dv_device" }] } };
    const device = { id: "b", name: "B", config: { triggers: [{ trigger: "device", device_id: "dv_device" }] } };
    const { editable, todo, manual } = affectedAutomations([both, device], ctx());
    // Automatisation de l'utilisateur : changements listés, jamais réécrite.
    expect(editable).toEqual([]);
    expect(todo.map((t) => t.automation.name)).toEqual(["A"]);
    expect(todo[0].changes).toEqual(["dreame_vacuum.vacuum_clean_segment → dreame_control.vacuum_clean_segment"]);
    expect(manual.map((m) => m.name)).toEqual(["A", "B"]);
  });

  it("retargetAutomation réécrit aussi les actions dreame_vacuum.* (relecture avant écriture)", async () => {
    const saved: Array<Record<string, any>> = [];
    const api = {
      get: async () => ({ id: "a", actions: [{ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" } }] }),
      save: async (_id: string, c: Record<string, any>) => saved.push(c),
    };
    expect(await retargetAutomation("a", ctx(), api)).toBe("updated");
    expect(saved[0].actions[0].action).toBe("dreame_control.vacuum_clean_segment");
  });
});

describe("correction rejouable après la bascule", () => {
  /** Stockage du navigateur. */
  const data = new Map<string, string>();
  beforeEach(() => {
    data.clear();
    vi.stubGlobal("localStorage", { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v), removeItem: (k: string) => void data.delete(k) });
  });
  afterEach(() => vi.unstubAllGlobals());

  it("enregistrée par robot, relue, puis effacée", () => {
    const fix = { renames: [...renames], deviceIds: ["dv_device"], registryIds: ["dv_reg_vacuum"] };
    savePendingFix("e1", fix);
    expect(loadPendingFix("e1")).toEqual(fix);
    expect(loadPendingFix("e2")).toBeUndefined();
    clearPendingFix("e1");
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("bascule reprise : ce qu'on savait avant l'interruption est gardé, complété par ce qu'on lit ensuite", () => {
    const before = { renames: [renames[0]], deviceIds: ["dv_device"], registryIds: ["dv_reg_vacuum"], otherRobots: false };
    const now = { renames: [...renames], deviceIds: [], registryIds: ["dv_reg_sensor"], otherRobots: true };
    expect(mergeFixes(before, now)).toEqual({ renames, deviceIds: ["dv_device"], registryIds: ["dv_reg_vacuum", "dv_reg_sensor"], otherRobots: false });
    // Enregistrée par une version qui ne notait pas s'il y a d'autres robots.
    expect(mergeFixes({ ...before, otherRobots: undefined }, now).otherRobots).toBe(true);
  });

  it("contenu invalide : ignoré sans erreur", () => {
    data.set("dreame_control.migration_fix.e1", "{pas du json");
    expect(loadPendingFix("e1")).toBeUndefined();
    data.set("dreame_control.migration_fix.e1", JSON.stringify({ renames: [{ from: 1 }], deviceIds: [], registryIds: [] }));
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("seuls les renommages faits (ancien identifiant disparu de HA) sont rejoués", () => {
    expect(renamesDone(renames, [{ entity_id: "sensor.robot_cleaning_history_2" }])).toEqual([renames[0]]);
  });

  it("entité désactivée (sans état, encore au registre) : renommage pas pris pour fait", () => {
    // Une entité désactivée dont le renommage a échoué garde son ancien identifiant au registre.
    expect(renamesDone(renames, [{ entity_id: renames[0].from }])).toEqual([renames[1]]);
  });

  it("carte de reprise ignorée : retenue par automatisation, revient seulement pour une nouvelle", () => {
    const list = [{ id: "a1", name: "Cuisine" }, { id: "a2", name: "Salon" }];
    saveDismissedRepair("e1", repairKeys(list));
    expect(isDismissedRepair("e1", repairKeys([...list].reverse()))).toBe(true);
    // Une corrigée à la main (liste réduite) : la carte ne revient pas pour l'autre.
    expect(isDismissedRepair("e1", repairKeys([list[1]]))).toBe(true);
    // Liste différente au rechargement (correction en attente → liste du robot) : sous-ensemble, rien.
    expect(isDismissedRepair("e2", repairKeys(list))).toBe(false);
    expect(isDismissedRepair("e1", repairKeys([...list, { id: "a3", name: "Chambre" }]))).toBe(false);
    // Les ignorées s'accumulent.
    saveDismissedRepair("e1", ["a3"]);
    expect(isDismissedRepair("e1", ["a1", "a2", "a3"])).toBe(true);
    data.set("dreame_control.migration_fix_dismissed.e1", "{cassé");
    expect(isDismissedRepair("e1", ["a1"])).toBe(false);
  });
});

describe("migrateConfig : déclencheurs d'événements dreame_vacuum_*", () => {
  const onEvent = (trigger: Record<string, unknown>): { id: string; alias: string; triggers: Array<Record<string, any>> } => ({ id: "fin", alias: "Fin de nettoyage", triggers: [{ trigger: "event", ...trigger }] });

  it("sans filtre d'entité alors qu'un autre robot reste sous Dreame Vacuum : à la main", () => {
    const others = ctx({ source: { deviceIds: ["dv_device"], registryIds: ["dv_reg_vacuum"], otherRobots: true } });
    const r = migrateConfig(onEvent({ event_type: "dreame_vacuum_task_status" }), others);
    expect(r.manual).toBe(true);
    expect(r.changed).toBe(false);
    // Filtre sur ce robot : réécrit quand même.
    const f = migrateConfig(onEvent({ event_type: "dreame_vacuum_task_status", event_data: { entity_id: "vacuum.robot" } }), others);
    expect(f.changed).toBe(true);
    expect(f.manual).toBe(false);
  });

  it("sans filtre et sans savoir s'il reste un autre robot (reprise, registre illisible) : à la main", () => {
    for (const source of [undefined, "unknown" as const, { deviceIds: [], registryIds: [] }]) {
      const r = migrateConfig(onEvent({ event_type: "dreame_vacuum_task_status" }), ctx({ source }));
      expect(r.manual, JSON.stringify(source)).toBe(true);
      expect(r.changed).toBe(false);
    }
  });

  it("événement du robot (ou sans filtre) réécrit en dreame_control_*", () => {
    const a = migrateConfig(onEvent({ event_type: "dreame_vacuum_task_status", event_data: { entity_id: "vacuum.robot" } }), ctx());
    expect(a.changed).toBe(true);
    expect(a.manual).toBe(false);
    expect(a.config.triggers[0]).toEqual({ trigger: "event", event_type: "dreame_control_task_status", event_data: { entity_id: "vacuum.robot" } });
    const b = migrateConfig(onEvent({ event_type: ["dreame_vacuum_error", "other_event"] }), ctx());
    expect(b.config.triggers[0].event_type).toEqual(["dreame_control_error", "other_event"]);
    expect(b.manual).toBe(false);
  });

  it("autre robot, filtre par modèle ou événement inconnu : à corriger à la main", () => {
    for (const trigger of [
      { event_type: "dreame_vacuum_task_status", event_data: { entity_id: "vacuum.autre" } },
      { event_type: "dreame_vacuum_task_status", event_data: { entity_id: "{{ x }}" } },
      { event_type: "dreame_vacuum_inconnu" },
    ]) {
      const r = migrateConfig(onEvent(trigger), ctx());
      expect(r.manual, JSON.stringify(trigger)).toBe(true);
      expect(r.changed).toBe(false);
    }
  });

  it("événements sans rapport : intacts", () => {
    const r = migrateConfig(onEvent({ event_type: "dreame_control_task_status" }), ctx());
    expect(r).toMatchObject({ changed: false, manual: false });
  });
});
