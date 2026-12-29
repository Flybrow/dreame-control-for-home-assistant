// @vitest-environment happy-dom
// Bascule depuis Dreame Vacuum quand Home Assistant ne répond pas (liaison coupée, démarrage) : la
// correction en attente n'est oubliée que si tout a pu être lu, et tout est relu au retour.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/migration-card";
import { loadPendingFix, savePendingFix } from "../../src/views/migration-rules";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Card = HTMLElement & { updateComplete: Promise<boolean>; hass: HomeAssistant };

const RENAMES = [{ from: "vacuum.robot_2", to: "vacuum.robot" }];
const PENDING = { renames: RENAMES, deviceIds: [], registryIds: [] };
const PLAN = { available: true, source_title: "Dreame Vacuum", renames: RENAMES, unmatched: [] };
const start = (id: string, alias: string) => ({ id, alias, triggers: [], actions: [{ action: "vacuum.start", target: { entity_id: "vacuum.robot_2" } }] });
/** Automatisation de l'utilisateur et programmation du Planning, qui visent encore l'ancien identifiant. */
const USER = start("le_soir", "Le soir");
const OWN = start("dreame_control_matin", "Matin");
const CONFIGS: Record<string, unknown> = { "automation.le_soir": USER, "automation.matin": OWN };

/** Ce que répond la bibliothèque de Home Assistant à une demande en cours quand la liaison tombe. */
const lost = () => Promise.reject({ type: "result", success: false, error: { code: 3, message: "Connection lost" } });

interface Options {
  plan?: unknown;
  /** Lecture d'une automatisation : sa réponse à la place de la vraie. */
  config?: (entityId: string) => unknown;
  /** Recherche des automatisations liées au robot : sa réponse à la place de la vraie. */
  related?: () => unknown;
  registry?: unknown;
  run?: unknown;
  /** Entité encore fournie par Dreame Vacuum. */
  source?: boolean;
  connected?: boolean;
  state?: string;
  /** Automatisations pas encore chargées (démarrage). */
  automations?: boolean;
  /** Robot pas encore chargé par l'intégration. */
  starting?: boolean;
}

const mount = async (opts: Options = {}) => {
  const automations = [
    entity("automation.le_soir", "on", { id: USER.id, friendly_name: USER.alias }),
    entity("automation.matin", "on", { id: OWN.id, friendly_name: OWN.alias }),
  ];
  const fake = fakeHass({
    states: [entity("vacuum.robot", "docked"), ...(opts.automations === false ? [] : automations)],
    ws: {
      "dreame_control/migration/plan": opts.plan ?? { available: false },
      "dreame_control/migration/run": opts.run ?? { renamed: 1, failed: [] },
      "search/related": () => opts.related?.() ?? { automation: ["automation.le_soir", "automation.matin"] },
      "automation/config": (m: Record<string, unknown>) => {
        const id = String(m.entity_id);
        return opts.config?.(id) ?? { config: structuredClone(CONFIGS[id]) };
      },
      "config/entity_registry/list": opts.registry ?? [{ id: "r", entity_id: "vacuum.robot", platform: "dreame_control" }],
    },
    // Fichier de l'éditeur : lisible, sauf l'automatisation dont la configuration ne l'est pas.
    callApi: async (method: string, path: string) => {
      const [entityId, config] = Object.entries(CONFIGS).find(([, c]) => path.endsWith(`/${(c as { id: string }).id}`))!;
      if (method !== "GET") return null;
      if (await opts.config?.(entityId)) throw { status_code: 503, body: null };
      return structuredClone(config) as Record<string, unknown>;
    },
  });
  Object.assign(fake.hass.connection, { connected: opts.connected ?? true });
  fake.hass.config = { state: opts.state ?? "RUNNING" };
  if (opts.source) fake.hass.entities = { "vacuum.autre": { entity_id: "vacuum.autre", platform: "dreame_vacuum" } };
  const el = document.createElement("dc-migration-card") as Card;
  const device = fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }, { device_ids: ["d1"], ...(opts.starting ? { starting: true } : {}) });
  Object.assign(el, { hass: fake.hass, device });
  document.body.append(el);
  await settle(el, 12);
  /** Nouvel état de Home Assistant (liaison, démarrage), comme son interface le transmet aux cartes. */
  const update = async (patch: { connected?: boolean; state?: string; states?: HomeAssistant["states"] }) => {
    if (patch.connected !== undefined) Object.assign(fake.hass.connection, { connected: patch.connected });
    el.hass = { ...el.hass, ...(patch.states ? { states: patch.states } : {}), ...(patch.state ? { config: { state: patch.state } } : {}) };
    await settle(el, 12);
  };
  return { el, update, automations, device, ...fake };
};
const text = (el: Card) => el.shadowRoot!.textContent!.replace(/\s+/g, " ").trim();
const CHANGE = "vacuum.robot_2 → vacuum.robot";

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("correction en attente", () => {
  it("tout est lu : listée, et gardée tant qu'il reste quelque chose à corriger", async () => {
    savePendingFix("e1", PENDING);
    const { el } = await mount();
    expect(text(el)).toContain(CHANGE);
    expect(text(el)).toContain("Matin");
    expect(loadPendingFix("e1")).toEqual(PENDING);
  });

  it("onglet ouvert pendant une coupure : rien n'est demandé ni oublié ; lue dès le retour de la liaison", async () => {
    savePendingFix("e1", PENDING);
    const { el, update, callWS } = await mount({ connected: false });
    expect(callWS).not.toHaveBeenCalled();
    expect(loadPendingFix("e1")).toEqual(PENDING);
    await update({ connected: true });
    expect(text(el)).toContain(CHANGE);
  });

  it("Home Assistant démarre (automatisations pas encore chargées) : attendue, puis lue une fois démarré", async () => {
    savePendingFix("e1", PENDING);
    const { el, update, callWS, hass, automations } = await mount({ state: "STARTING", automations: false });
    expect(callWS).not.toHaveBeenCalled();
    expect(loadPendingFix("e1")).toEqual(PENDING);
    await update({ state: "RUNNING", states: { ...hass.states, ...Object.fromEntries(automations.map((a) => [a.entity_id, a])) } });
    expect(text(el)).toContain(CHANGE);
  });

  it("liaison perdue pendant la lecture : gardée, relue au retour", async () => {
    savePendingFix("e1", PENDING);
    let down = true;
    const { el, update } = await mount({ config: () => (down ? lost() : undefined) });
    expect(loadPendingFix("e1")).toEqual(PENDING);
    expect(el.hasAttribute("hidden")).toBe(true);
    await update({ connected: false });
    down = false;
    await update({ connected: true });
    expect(text(el)).toContain(CHANGE);
  });

  it("Home Assistant redémarre pendant la lecture (automatisations retirées) : gardée", async () => {
    savePendingFix("e1", PENDING);
    let card: Card | undefined;
    const answers: Array<() => void> = [];
    const pending = mount({
      config: () =>
        new Promise((_, reject) => answers.push(() => reject({ code: "not_found", message: "Entity not found" }))),
    });
    await vi.waitFor(() => expect(answers.length).toBeGreaterThanOrEqual(2));
    card = document.querySelector<Card>("dc-migration-card")!;
    card.hass = { ...card.hass, config: { state: "NOT_RUNNING" } };
    answers.forEach((answer) => answer());
    await pending;
    await vi.waitFor(() => expect(answers.length).toBeGreaterThanOrEqual(4));
    answers.forEach((answer) => answer());
    await settle(card, 12);
    expect(loadPendingFix("e1")).toEqual(PENDING);
  });

  it("registre illisible : gardée", async () => {
    savePendingFix("e1", PENDING);
    const { el } = await mount({ registry: () => Promise.reject(new Error("x")) });
    expect(el.hasAttribute("hidden")).toBe(true);
    expect(loadPendingFix("e1")).toEqual(PENDING);
  });

  it("automatisations supprimées entre-temps : oubliée (elles ne reviendront pas)", async () => {
    savePendingFix("e1", PENDING);
    await mount({ config: () => Promise.reject({ code: "not_found", message: "Entity not found" }) });
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("programmations mises à jour alors qu'une automatisation est illisible : gardée pour elle", async () => {
    savePendingFix("e1", PENDING);
    const { el, callApi } = await mount({ config: (id) => (id === "automation.le_soir" ? lost() : undefined) });
    expect(text(el)).toContain("Matin");
    expect(text(el)).not.toContain("Le soir");
    callApi.mockImplementation(async (method) => (method === "GET" ? structuredClone(OWN) : null));
    buttonText(el.shadowRoot!, fr("migration_repair_run"))!.click();
    await settle(el, 12);
    expect(text(el)).toContain(fr("migration_automations_done", { count: 1, failed: 0, manual: 0 }));
    expect(loadPendingFix("e1")).toEqual(PENDING);
  });
});

describe("bascule alors qu'une automatisation est illisible", () => {
  it("nommée avant, confirmée à part, et gardée pour plus tard", async () => {
    const confirm = vi.fn((_text: string) => true);
    vi.stubGlobal("confirm", confirm);
    const { el } = await mount({ plan: PLAN, registry: [], config: (id) => (id === "automation.le_soir" ? lost() : undefined) });
    const warning = fr("migration_automations_unreadable", { error: "Le soir" });
    expect(text(el)).toContain(warning);
    // « Matin », lue, sera corrigée : l'avertissement ne parle que des autres.
    expect(warning).toBe("Automatisations du robot non lues (Le soir) : la bascule ne les corrige pas, leur correction sera proposée ici dès qu'elles pourront être lues.");
    // Celle qui a pu être lue reste annoncée.
    expect(text(el)).toContain(fr("migration_automations", { count: 1 }));
    buttonText(el.shadowRoot!, fr("migration_run"))!.click();
    await settle(el, 12);
    expect(confirm.mock.calls[0][0]).toBe(fr("migration_confirm_without_automations"));
    expect(confirm.mock.calls[0][0]).toContain("Des automatisations du robot n'ont pas pu être lues : la bascule ne les corrigera pas");
    expect(text(el)).toContain(warning);
    // Il reste quelque chose à faire : le compte rendu est un avertissement, même si la bascule a réussi.
    expect(el.shadowRoot!.querySelector(".message")!.classList.contains("error")).toBe(true);
    expect(loadPendingFix("e1")).toMatchObject({ renames: RENAMES });
  });

  it("liaison perdue pendant la bascule : l'erreur est dite, puis l'état réel relu au retour", async () => {
    vi.stubGlobal("confirm", () => true);
    const { el, update } = await mount({ plan: PLAN, registry: [], run: lost });
    buttonText(el.shadowRoot!, fr("migration_run"))!.click();
    await settle(el, 12);
    expect(text(el)).toBe(fr("error_prefix", { error: fr("error_connection_lost") }));
    await update({ connected: false });
    await update({ connected: true });
    expect(buttonText(el.shadowRoot!, fr("migration_run"))!.disabled).toBe(false);
    expect(text(el)).not.toContain(fr("error_connection_lost"));
  });
});

describe("lectures qui se croisent ou tombent mal", () => {
  const plans = (callWS: ReturnType<typeof fakeHass>["callWS"]) => callWS.mock.calls.filter(([m]) => m.type === "dreame_control/migration/plan").length;

  it("lecture d'avant la coupure qui échoue après la relecture réussie : ignorée", async () => {
    let fail: (() => void) | undefined;
    const { el, update } = await mount({
      plan: PLAN,
      registry: [],
      related: () => (fail ? undefined : new Promise((_, reject) => (fail = () => reject({ code: "timeout", message: "trop long" })))),
    });
    await update({ connected: false });
    await update({ connected: true });
    expect(text(el)).toContain("Matin");
    fail!();
    await settle(el, 12);
    expect(text(el)).toContain("Matin");
    expect(text(el)).not.toContain("trop long");
  });

  const ROBOT = { id: "r", entity_id: "vacuum.robot_2", platform: "dreame_control", device_id: "d1" };
  /** « Le soir » passe par l'appareil du robot : à vérifier à la main si c'est aussi celui de Dreame Vacuum. */
  const byDevice = (id: string) =>
    id === "automation.le_soir" ? { config: { ...USER, actions: [], triggers: [{ trigger: "device", domain: "vacuum", device_id: "d1", type: "docked" }] } } : undefined;
  it.each<[string, { old: unknown; now: unknown }, (answer: () => unknown) => Options]>([
    ["automatisations", { old: { automation: [] }, now: undefined }, (related) => ({ related, registry: [] })],
    ["plan", { old: { available: false }, now: PLAN }, (plan) => ({ plan, registry: [] })],
    ["registre", { old: [], now: [ROBOT] }, (registry) => ({ registry, config: byDevice })],
  ])("%s : la réponse d'avant la coupure, reçue après la relecture, ne la remplace pas", async (_what, { old, now }, options) => {
    let answer: (() => void) | undefined;
    const { el, update } = await mount({ plan: PLAN, ...options(() => (answer ? now : new Promise((resolve) => (answer = () => resolve(old))))) });
    await update({ connected: false });
    await update({ connected: true });
    const shown = text(el);
    expect(shown).toContain("Matin");
    answer!();
    await settle(el, 12);
    expect(text(el)).toBe(shown);
  });

  /** Lectures d'automatisations retenues tant que `holding` vaut vrai, puis ratées toutes ensemble. */
  const held = () => {
    const late: Array<() => void> = [];
    const reads = {
      holding: true,
      config: () => (reads.holding ? new Promise((_, reject) => late.push(() => reject({ code: "timeout", message: "trop long" }))) : undefined),
      fail: () => {
        expect(late.length).toBeGreaterThan(0);
        late.forEach((answer) => answer());
      },
    };
    return reads;
  };

  it("liaison coupée pendant la lecture des automatisations : son erreur n'est pas affichée", async () => {
    let fail!: () => void;
    const { el, update } = await mount({ plan: PLAN, registry: [], related: () => new Promise((_, reject) => (fail = () => reject({ code: "x", message: "trop tard" }))) });
    await update({ connected: false });
    fail();
    await settle(el, 12);
    expect(text(el)).toContain(fr("migration_title"));
    expect(text(el)).not.toContain("trop tard");
  });

  it("correction relue après une coupure : la lecture d'avant, qui échoue plus tard, ne l'efface pas", async () => {
    savePendingFix("e1", PENDING);
    const reads = held();
    const { el, update } = await mount({ config: reads.config });
    reads.holding = false;
    await update({ connected: false });
    await update({ connected: true });
    expect(text(el)).toContain("Le soir");
    reads.fail();
    await settle(el, 12);
    expect(text(el)).toContain("Le soir");
  });

  it("correction lancée pendant une relecture : celle-ci, qui échoue ensuite, n'efface pas ce qui reste à faire", async () => {
    savePendingFix("e1", PENDING);
    const reads = held();
    reads.holding = false;
    const { el, update } = await mount({ config: reads.config });
    reads.holding = true;
    await update({ connected: false });
    await update({ connected: true });
    reads.holding = false;
    buttonText(el.shadowRoot!, fr("migration_repair_run"))!.click();
    await settle(el, 12);
    expect(text(el)).toContain("Le soir");
    reads.fail();
    await settle(el, 12);
    expect(text(el)).toContain("Le soir");
  });

  it("retour de la liaison annoncé avant la fin du redémarrage : pas d'erreur affichée, tout est relu ensuite", async () => {
    let loaded = false;
    const { el, update } = await mount({ plan: () => (loaded ? PLAN : Promise.reject({ code: "unknown_command", message: "Unknown command." })), registry: [], source: true });
    expect(text(el)).toContain("Unknown command.");
    await update({ state: "NOT_RUNNING" });
    expect(text(el)).not.toContain("Unknown command.");
    loaded = true;
    await update({ state: "RUNNING" });
    expect(buttonText(el.shadowRoot!, fr("migration_run"))!.disabled).toBe(false);
  });

  it("réponse reçue une fois Home Assistant arrêté : ignorée", async () => {
    let fail!: () => void;
    const { el, update } = await mount({ plan: () => new Promise((_, reject) => (fail = () => reject({ code: "x", message: "trop tard" }))), source: true });
    await update({ state: "NOT_RUNNING" });
    fail();
    await settle(el, 12);
    expect(text(el)).not.toContain("trop tard");
  });

  it("robot chargé après Home Assistant : attendu, puis lu", async () => {
    let loaded = false;
    const { el, callWS, device } = await mount({ starting: true, source: true, registry: [], plan: () => (loaded ? PLAN : Promise.reject({ code: "not_found", message: "Unknown entry" })) });
    expect(plans(callWS)).toBe(0);
    expect(el.hasAttribute("hidden")).toBe(true);
    loaded = true;
    Object.assign(el, { device: { ...device, starting: undefined } });
    await settle(el, 12);
    expect(plans(callWS)).toBe(1);
    expect(el.hasAttribute("hidden")).toBe(false);
  });

  it("liaison perdue puis retrouvée pendant la bascule : rien n'est relu avant sa fin", async () => {
    vi.stubGlobal("confirm", () => true);
    let finish!: (result: unknown) => void;
    const { el, update, callWS } = await mount({ plan: PLAN, registry: [], run: () => new Promise((resolve) => (finish = resolve)) });
    buttonText(el.shadowRoot!, fr("migration_run"))!.click();
    await settle(el, 12);
    const before = plans(callWS);
    await update({ connected: false });
    await update({ connected: true });
    expect(plans(callWS)).toBe(before);
    finish({ renamed: 1, failed: [] });
    await settle(el, 12);
    expect(text(el)).toContain("Bascule terminée");
  });

  it("compte rendu de la bascule : encore là après une coupure", async () => {
    vi.stubGlobal("confirm", () => true);
    let done = false;
    const { el, update } = await mount({ plan: () => (done ? { available: false } : PLAN), registry: [], run: () => ((done = true), { renamed: 1, failed: [] }) });
    buttonText(el.shadowRoot!, fr("migration_run"))!.click();
    await settle(el, 12);
    expect(text(el)).toContain("Bascule terminée");
    await update({ connected: false });
    await update({ connected: true });
    expect(text(el)).toContain("Bascule terminée");
  });
});

describe("plan de bascule illisible", () => {
  const failing = () => {
    let fail = true;
    return { plan: () => (fail ? Promise.reject({ code: "not_found", message: "Unknown entry" }) : { available: false }), restore: () => (fail = false) };
  };

  it("jamais de Dreame Vacuum ici : rien n'est affiché", async () => {
    const { el } = await mount({ plan: failing().plan, automations: false, config: () => Promise.reject({ code: "not_found" }) });
    expect(el.hasAttribute("hidden")).toBe(true);
    expect(text(el)).toBe("");
  });

  it("Dreame Vacuum supprimé par une bascule (correction en attente) : l'erreur est dite", async () => {
    savePendingFix("e1", PENDING);
    const { el } = await mount({ plan: failing().plan, config: () => Promise.reject({ code: "not_found" }) });
    expect(text(el)).toContain("Unknown entry");
  });

  it("Dreame Vacuum présent : l'erreur est dite, et disparaît une fois Home Assistant redémarré", async () => {
    const { plan, restore } = failing();
    const { el, update } = await mount({ plan, source: true, config: () => Promise.reject({ code: "not_found" }) });
    expect(text(el)).toContain(fr("error_prefix", { error: `${fr("error_not_found")} (Unknown entry)` }));
    restore();
    await update({ state: "NOT_RUNNING" });
    await update({ state: "RUNNING" });
    expect(el.hasAttribute("hidden")).toBe(true);
  });
});
