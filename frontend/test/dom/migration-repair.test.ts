// @vitest-environment happy-dom
// Carte de bascule : rien à proposer (carte masquée), aperçu de la bascule (entités sans
// équivalent, détail des renommages), et reprise de la correction des automatisations après
// la bascule (corriger, ignorer — ignorée, elle ne revient pas —, correction en attente oubliée).

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/migration-card";
import { loadPendingFix, savePendingFix } from "../../src/views/migration-rules";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Card = HTMLElement & { updateComplete: Promise<boolean> };

/** Programmation de Dreame Control qui appelle encore une action de Dreame Vacuum : réécrite. */
const FIXABLE = {
  id: "dreame_control_cuisine",
  alias: "Cuisine",
  triggers: [{ trigger: "time", at: "10:00:00" }],
  actions: [{ alias: "dc:clean", action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" }, data: { segments: [1] } }],
};
/** Automatisation de l'utilisateur : jamais réécrite, listée avec les changements à faire. */
const USER = {
  id: "le_soir",
  alias: "Le soir",
  triggers: [{ trigger: "sun", event: "sunset" }],
  actions: [{ action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" }, data: { segments: [2] } }],
};
/** La sienne aussi, même avec une étape copiée du Planning (repère « dc: ») et rangée dans un bloc. */
const COPIED = {
  id: "copiee",
  alias: "Étape copiée",
  triggers: [{ trigger: "sun", event: "sunset" }],
  actions: [{ if: [], then: [{ alias: "dc:clean", action: "dreame_vacuum.vacuum_clean_segment", target: { entity_id: "vacuum.robot" }, data: { segments: [3] } }] }],
};
/** Action de Dreame Vacuum sans équivalent : à corriger à la main. */
const MANUAL = { id: "manuelle", alias: "Manuelle", triggers: [], actions: [{ action: "dreame_vacuum.inconnue", target: { entity_id: "vacuum.robot" } }] };
const CONFIGS: Record<string, Record<string, unknown>> = { dreame_control_cuisine: FIXABLE, manuelle: MANUAL, le_soir: USER, copiee: COPIED };

interface Options {
  plan?: unknown;
  automations?: string[];
  admin?: boolean;
  /** Réponse à la relecture d'une automatisation avant sa correction. */
  get?: (id: string) => unknown;
  registry?: unknown;
  /** Entité encore fournie par Dreame Vacuum. */
  source?: boolean;
}

const mount = async (opts: Options = {}) => {
  const ids = opts.automations ?? ["dreame_control_cuisine", "manuelle"];
  /** Fichier de l'éditeur de HA : garde ce qui y est écrit (les configurations chargées, elles, suivent plus tard). */
  const file = structuredClone(CONFIGS);
  const fake = fakeHass({
    admin: opts.admin,
    states: [entity("vacuum.robot", "docked"), ...ids.map((id) => entity(`automation.${id}`, "on", { id, friendly_name: CONFIGS[id].alias as string }))],
    ws: {
      "dreame_control/migration/plan": opts.plan ?? { available: false },
      "search/related": { automation: ids.map((id) => `automation.${id}`) },
      "automation/config": (m: Record<string, unknown>) => ({ config: structuredClone(CONFIGS[String(m.entity_id).slice("automation.".length)]) }),
      "config/entity_registry/list": opts.registry ?? [],
    },
    callApi: async (method: string, path: string, data?: Record<string, unknown>) => {
      const id = decodeURIComponent(path.split("/").pop()!);
      if (method === "GET") return opts.get ? opts.get(id) : structuredClone(file[id]);
      file[id] = structuredClone(data!);
      return null;
    },
  });
  (fake.hass as { services?: unknown }).services = { dreame_control: { vacuum_clean_segment: {} } };
  if (opts.source) fake.hass.entities = { "vacuum.dv": { entity_id: "vacuum.dv", platform: "dreame_vacuum" } };
  const el = document.createElement("dc-migration-card") as Card;
  Object.assign(el, { hass: fake.hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }, { device_ids: ["d1"] }) });
  document.body.append(el);
  await settle(el, 10);
  return { el, ...fake };
};
const root = (el: Card) => el.shadowRoot!;
const calls = (callApi: ReturnType<typeof fakeHass>["callApi"], verb: string) => callApi.mock.calls.filter(([method]) => method === verb);
const posts = (callApi: ReturnType<typeof fakeHass>["callApi"]) => calls(callApi, "POST");

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("bascule : rien à proposer", () => {
  it("pas de Dreame Vacuum ni d'automatisation à corriger : carte masquée", async () => {
    const { el } = await mount({ automations: [] });
    expect(el.hasAttribute("hidden")).toBe(true);
    expect(root(el).textContent!.trim()).toBe("");
  });

  it("plan illisible, Dreame Vacuum présent : dit, avec sa raison ; relu au retour sur l'onglet", async () => {
    let fail = true;
    const { el } = await mount({ plan: () => (fail ? Promise.reject(new Error("registre verrouillé")) : { available: false }), automations: [], source: true });
    expect(el.hasAttribute("hidden")).toBe(false);
    expect(root(el).querySelector("h3")!.textContent).toBe(fr("migration_title"));
    expect(root(el).querySelector(".message")!.textContent).toBe(fr("error_prefix", { error: "registre verrouillé" }));
    fail = false;
    el.remove();
    document.body.append(el);
    await settle(el, 10);
    expect(el.hasAttribute("hidden")).toBe(true);
  });

  it("plan illisible après une bascule : la correction à terminer reste proposée", async () => {
    const { el } = await mount({ plan: () => Promise.reject(new Error("x")) });
    expect(root(el).textContent).toContain(fr("migration_repair_title"));
  });

  it("non-administrateur : rien demandé au serveur", async () => {
    const { el, callWS } = await mount({ admin: false });
    expect(callWS).not.toHaveBeenCalled();
    expect(el.hasAttribute("hidden")).toBe(true);
  });

  it("utilisateur pas encore connu, puis administrateur : rien demandé avant, plan lu ensuite", async () => {
    const { el, hass, callWS } = await mount({ plan: { available: true, source_title: "Dreame Vacuum", renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }], unmatched: [] } });
    // Premier affichage sans utilisateur : la carte attend.
    document.body.innerHTML = "";
    callWS.mockClear();
    const card = document.createElement("dc-migration-card") as Card;
    const anonymous = { ...hass, user: undefined } as typeof hass;
    Object.assign(card, { hass: anonymous, device: (el as unknown as { device: unknown }).device });
    document.body.append(card);
    await settle(card, 5);
    expect(callWS).not.toHaveBeenCalled();
    (card as unknown as { hass: typeof hass }).hass = hass;
    await settle(card, 10);
    expect(callWS.mock.calls.some(([m]) => (m as { type: string }).type === "dreame_control/migration/plan")).toBe(true);
    expect(card.hasAttribute("hidden")).toBe(false);
  });
});

describe("bascule : aperçu", () => {
  const PLAN = {
    available: true,
    source_title: "Dreame Vacuum (salon)",
    renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }],
    unmatched: ["sensor.robot_2_camera", "switch.robot_2_x"],
  };

  it("entités sans équivalent listées ; détail des renommages à la demande", async () => {
    const { el } = await mount({ plan: PLAN, automations: [] });
    expect(el.hasAttribute("hidden")).toBe(false);
    expect(root(el).textContent).toContain(fr("migration_unmatched", { count: 2 }));
    expect(root(el).textContent).toContain("sensor.robot_2_camera");
    expect(root(el).textContent).not.toContain("vacuum.robot_2 →");
    buttonText(root(el), fr("migration_show"))!.click();
    await settle(el);
    expect(root(el).textContent).toContain("vacuum.robot_2 → vacuum.robot");
    buttonText(root(el), fr("migration_hide"))!.click();
    await settle(el);
    expect(root(el).textContent).not.toContain("vacuum.robot_2 →");
  });

  it("registre des entités illisible : la bascule reste proposée", async () => {
    const { el } = await mount({ plan: PLAN, automations: [], registry: () => Promise.reject(new Error("x")) });
    expect(buttonText(root(el), fr("migration_run"))!.disabled).toBe(false);
  });
});

describe("bascule faite : reprise de la correction", () => {
  it("automatisations à corriger et à reprendre à la main : nommées, deux choix", async () => {
    const { el } = await mount();
    expect(root(el).querySelector("h3")!.textContent).toBe(fr("migration_repair_title"));
    expect(root(el).textContent).toContain(fr("migration_repair_schedules", { count: 1 }));
    expect(root(el).textContent).toContain(fr("migration_automations_manual", { count: 1 }));
    expect(root(el).textContent).toContain("Cuisine");
    expect(root(el).textContent).toContain("Manuelle");
    expect(buttonText(root(el), fr("migration_repair_run"))).toBeDefined();
    expect(buttonText(root(el), fr("migration_repair_dismiss"))).toBeDefined();
  });

  it("à la main seulement (rien à corriger automatiquement) : pas de reprise proposée", async () => {
    const { el } = await mount({ automations: ["manuelle"] });
    expect(el.hasAttribute("hidden")).toBe(true);
  });

  it("corriger : relue puis réécrite vers Dreame Control ; compte rendu (une reste à la main)", async () => {
    const { el, callApi } = await mount();
    buttonText(root(el), fr("migration_repair_run"))!.click();
    await settle(el, 10);
    const written = posts(callApi);
    expect(written.map(([, path]) => path)).toEqual(["config/automation/config/dreame_control_cuisine"]);
    expect((written[0][2] as typeof FIXABLE).actions[0].action).toBe("dreame_control.vacuum_clean_segment");
    const status = root(el).querySelector('[role="status"]')!;
    expect(status.textContent).toBe(fr("migration_automations_done", { count: 1, failed: 0, manual: 1 }));
    expect(status.classList.contains("error")).toBe(true);
    expect(buttonText(root(el), fr("migration_repair_run"))).toBeUndefined();
    // Celle qui reste à la main est toujours nommée.
    expect(root(el).textContent).toContain("Manuelle");
  });

  it("corrigée entre-temps dans Home Assistant : plus rien à corriger, rien écrit", async () => {
    let done = false;
    const rewritten = { ...FIXABLE, actions: [{ ...FIXABLE.actions[0], action: "dreame_control.vacuum_clean_segment" }] };
    const { el, callApi } = await mount({ automations: ["dreame_control_cuisine"], get: () => structuredClone(done ? rewritten : FIXABLE) });
    done = true;
    buttonText(root(el), fr("migration_repair_run"))!.click();
    await settle(el, 10);
    expect(posts(callApi)).toEqual([]);
    const status = root(el).querySelector('[role="status"]')!;
    expect(status.textContent).toBe(fr("migration_repair_nothing"));
    expect(status.classList.contains("error")).toBe(false);
  });

  it("relecture juste avant la correction impossible : rien écrit, échec compté", async () => {
    const reads: Record<string, number> = {};
    // Première lecture (liste) réussie, la relecture avant d'écrire échoue.
    const get = (id: string) => {
      reads[id] = (reads[id] ?? 0) + 1;
      return reads[id] === 1 ? structuredClone(CONFIGS[id]) : Promise.reject({ status_code: 500, message: "erreur" });
    };
    const { el, callApi } = await mount({ get });
    buttonText(root(el), fr("migration_repair_run"))!.click();
    await settle(el, 10);
    expect(posts(callApi)).toEqual([]);
    expect(root(el).querySelector('[role="status"]')!.textContent).toBe(fr("migration_automations_done", { count: 0, failed: 1, manual: 1 }));
  });

  it("automatisation de l'utilisateur : listée avec les changements et un lien, jamais réécrite", async () => {
    const pushState = vi.spyOn(history, "pushState").mockImplementation(() => undefined);
    const { el, callApi } = await mount({ automations: ["dreame_control_cuisine", "le_soir"] });
    expect(root(el).textContent).toContain(fr("migration_automations_todo", { count: 1 }));
    const todo = root(el).querySelector(".todo")!;
    expect(todo.textContent).toContain("Le soir");
    expect(todo.textContent).toContain("dreame_vacuum.vacuum_clean_segment → dreame_control.vacuum_clean_segment");
    buttonText(todo, fr("open_in_ha"))!.click();
    expect(pushState.mock.calls[0][2]).toBe("/config/automation/edit/le_soir");
    // Mise à jour : seule la programmation de Dreame Control est réécrite.
    buttonText(root(el), fr("migration_repair_run"))!.click();
    await settle(el, 10);
    expect(posts(callApi).map(([, path]) => path)).toEqual(["config/automation/config/dreame_control_cuisine"]);
    expect(root(el).querySelector('[role="status"]')!.textContent).toBe(fr("migration_automations_done", { count: 1, failed: 0, manual: 1 }));
  });

  it("étape copiée du Planning dans une automatisation de l'utilisateur : elle reste la sienne, jamais réécrite", async () => {
    const { el, callApi } = await mount({ automations: ["dreame_control_cuisine", "copiee"] });
    expect(root(el).querySelector(".todo")!.textContent).toContain("Étape copiée");
    buttonText(root(el), fr("migration_repair_run"))!.click();
    await settle(el, 10);
    expect(posts(callApi).map(([, path]) => path)).toEqual(["config/automation/config/dreame_control_cuisine"]);
  });

  it("toutes les automatisations de HA relues (bascule interrompue) : le fichier n'est lu que pour les nôtres", async () => {
    savePendingFix("e1", { renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }], deviceIds: [], registryIds: [] });
    const { el, callApi } = await mount({ automations: ["dreame_control_cuisine", "manuelle", "le_soir", "copiee"] });
    expect(root(el).querySelector(".todo")!.textContent).toContain("Le soir");
    expect(calls(callApi, "GET").map(([, path]) => path)).toEqual(["config/automation/config/dreame_control_cuisine"]);
  });

  it("programmation déjà réécrite, que HA n'a pas encore rechargée : pas reproposée, correction en attente oubliée", async () => {
    savePendingFix("e1", { renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }], deviceIds: [], registryIds: [] });
    const rewritten = { ...FIXABLE, actions: [{ ...FIXABLE.actions[0], action: "dreame_control.vacuum_clean_segment" }] };
    const { el } = await mount({ automations: ["dreame_control_cuisine"], get: () => rewritten });
    expect(el.hasAttribute("hidden")).toBe(true);
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("seulement des automatisations de l'utilisateur : listées, sans bouton de mise à jour", async () => {
    const { el, callApi } = await mount({ automations: ["le_soir"] });
    expect(el.hasAttribute("hidden")).toBe(false);
    expect(root(el).textContent).toContain("Le soir");
    expect(buttonText(root(el), fr("migration_repair_run"))).toBeUndefined();
    expect(posts(callApi)).toEqual([]);
  });

  it("ignorer : carte fermée, et elle ne revient pas pour les mêmes automatisations", async () => {
    const { el } = await mount();
    buttonText(root(el), fr("migration_repair_dismiss"))!.click();
    await settle(el);
    expect(el.hasAttribute("hidden")).toBe(true);
    document.body.innerHTML = "";
    const { el: again } = await mount();
    expect(again.hasAttribute("hidden")).toBe(true);
  });

  it("ignorer après une bascule interrompue : correction abandonnée (toutes les automatisations de HA seraient sinon relues à chaque affichage)", async () => {
    savePendingFix("e1", { renames: [{ from: "vacuum.robot_2", to: "vacuum.robot" }], deviceIds: [], registryIds: [] });
    const { el } = await mount();
    buttonText(root(el), fr("migration_repair_dismiss"))!.click();
    await settle(el);
    expect(loadPendingFix("e1")).toBeUndefined();
  });
});
