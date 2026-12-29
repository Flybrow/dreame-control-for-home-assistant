// @vitest-environment happy-dom
// Après la bascule depuis Dreame Vacuum : ce qui reste à corriger (bascule interrompue puis reprise,
// automatisation à changer à la main ou illisible, correction ratée) reste listé par son nom jusqu'à
// ce que ce soit fait ou ignoré. Faux Home Assistant qui garde ce qui lui est écrit, comme le vrai.

import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import type { DeviceInfo } from "../../src/api";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import { SCHEDULES_CHANGED } from "../../src/views/automations";
import "../../src/views/migration-card";
import { loadPendingFix, type RegistryEntity } from "../../src/views/migration-rules";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

type Card = HTMLElement & { updateComplete: Promise<boolean>; hass: HomeAssistant; device: DeviceInfo };
type Config = { id: string; alias: string; triggers: unknown[]; actions: Array<Record<string, unknown>> };

const VACUUM = { from: "vacuum.robot_2", to: "vacuum.robot" };
const BATTERY = { from: "sensor.robot_batterie_2", to: "sensor.robot_batterie" };

const start = (id: string, alias: string, target: string): Config => ({
  id,
  alias,
  triggers: [{ trigger: "time", at: "10:00:00" }],
  actions: [{ action: "vacuum.start", target: { entity_id: target } }],
});
/** Programmation du Planning, et automatisation de l'utilisateur déclenchée par l'appareil Dreame Vacuum. */
const matin = () => start("dreame_control_matin", "Matin", VACUUM.from);
const byDevice = (): Config => ({ id: "alerte", alias: "Alerte robot", triggers: [{ trigger: "device", domain: "vacuum", device_id: "dv", type: "docked" }], actions: [] });

/** Ce que contient Home Assistant, et ce que le serveur fait de la bascule. */
interface Home {
  registry: RegistryEntity[];
  file: Record<string, Config>;
  /** Automatisations illisibles pour le moment, par identifiant. */
  unreadable: Set<string>;
  plan: () => unknown;
  run: () => unknown;
}
let home: Home;

const row = (entity_id: string, platform: string, device_id: string): RegistryEntity => ({ id: `${platform}.${entity_id}`, entity_id, platform, device_id });
/** Renommage fait par le serveur : l'entité prend l'identifiant de celle de Dreame Vacuum, déjà supprimée. */
const rename = ({ from, to }: typeof VACUUM) => {
  home.registry = home.registry.filter((e) => e.platform !== "dreame_vacuum").map((e) => (e.entity_id === from ? { ...e, entity_id: to } : e));
};
const lost = () => Promise.reject({ type: "result", success: false, error: { code: 3, message: "Connection lost" } });

/** Automatisations liées à un appareil : elles le citent, ou une entité qu'il a encore. */
const related = (deviceId: string) => {
  const names = [deviceId, ...home.registry.filter((e) => e.device_id === deviceId).map((e) => e.entity_id)];
  return Object.values(home.file).filter((c) => names.some((name) => JSON.stringify(c).includes(`"${name}"`)));
};
const robotDevice = (): DeviceInfo => {
  const own = home.registry.filter((e) => e.platform === "dreame_control");
  const id = (domain: string) => own.find((e) => e.entity_id.startsWith(`${domain}.`))!.entity_id;
  return fakeDevice({ vacuum: { vacuum: id("vacuum") }, sensor: { battery_level: id("sensor") } }, { device_ids: [...new Set(home.registry.map((e) => e.device_id!))] });
};

const mount = async () => {
  const fake = fakeHass({
    states: Object.values(home.file).map((c) => entity(`automation.${c.id}`, "on", { id: c.id, friendly_name: c.alias })),
    ws: {
      "dreame_control/migration/plan": () => home.plan(),
      "dreame_control/migration/run": () => home.run(),
      "search/related": (m: Record<string, unknown>) => ({ automation: related(String(m.item_id)).map((c) => `automation.${c.id}`) }),
      "automation/config": (m: Record<string, unknown>) => {
        const id = String(m.entity_id).slice("automation.".length);
        return home.unreadable.has(id) ? lost() : { config: structuredClone(home.file[id]) };
      },
      "config/entity_registry/list": () => structuredClone(home.registry),
    },
    callApi: async (method: string, path: string, data?: Record<string, unknown>) => {
      const id = decodeURIComponent(path.split("/").pop()!);
      if (home.unreadable.has(id)) throw { status_code: 503, body: null };
      if (method === "GET") return structuredClone(home.file[id]);
      home.file[id] = structuredClone(data) as unknown as Config;
      return null;
    },
  });
  const el = document.createElement("dc-migration-card") as Card;
  Object.assign(el, { hass: fake.hass, device: robotDevice() });
  document.body.append(el);
  await settle(el, 15);
  /** Liaison coupée puis rétablie : la page relit aussi la liste des robots. */
  const cutAndBack = async () => {
    for (const connected of [false, true]) {
      Object.assign(fake.hass.connection, { connected });
      Object.assign(el, { hass: { ...el.hass }, device: robotDevice() });
      await settle(el, 15);
    }
  };
  return { el, cutAndBack, ...fake };
};
const text = (el: Card) => el.shadowRoot!.textContent!.replace(/\s+/g, " ").trim();
const click = async (el: Card, key: Parameters<typeof fr>[0]) => {
  buttonText(el.shadowRoot!, fr(key))!.click();
  await settle(el, 20);
};
const targetOf = (config: Config) => (config.actions[0].target as { entity_id: string }).entity_id;

beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  vi.stubGlobal("confirm", () => true);
  const renames = [VACUUM, BATTERY];
  home = {
    registry: [
      ...renames.flatMap(({ from, to }) => [row(from, "dreame_control", "dc"), row(to, "dreame_vacuum", "dv")]),
      row("light.salon", "hue", "lampe"),
    ],
    file: Object.fromEntries([matin(), byDevice()].map((c) => [c.id, c])),
    unreadable: new Set(),
    plan: () => (home.registry.some((e) => e.platform === "dreame_vacuum") ? { available: true, source_title: "Dreame Vacuum", renames, unmatched: [] } : { available: false }),
    run: () => {
      renames.forEach(rename);
      return { renamed: renames.length, failed: [] };
    },
  };
});
afterEach(() => {
  document.body.innerHTML = "";
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("bascule interrompue, puis reprise", () => {
  /** Le premier renommage est fait, puis Home Assistant s'arrête ; à la reprise, il ne reste que le second. */
  const interrupted = async () => {
    home.run = () => {
      rename(VACUUM);
      return lost();
    };
    const page = await mount();
    await click(page.el, "migration_run");
    expect(text(page.el)).toBe(fr("error_prefix", { error: fr("error_connection_lost") }));
    home.plan = () => ({ available: true, resume: true, source_title: "Dreame Vacuum", renames: [BATTERY], unmatched: [] });
    home.run = () => {
      rename(BATTERY);
      home.plan = () => ({ available: false });
      return { renamed: 1, failed: [] };
    };
    await page.cutAndBack();
    expect(text(page.el)).toContain(fr("migration_resume", { count: 1 }));
    return page;
  };

  it("les renommages d'avant l'interruption ne sont pas oubliés : programmation à mettre à jour, appareil supprimé signalé", async () => {
    const { el } = await interrupted();
    await click(el, "migration_run");
    expect(text(el)).toContain("Bascule terminée : 1 entités renommées");
    expect(loadPendingFix("e1")).toMatchObject({ renames: [VACUUM, BATTERY], deviceIds: ["dv"] });
    expect(text(el)).toContain("Matin");
    expect(text(el)).toContain("Alerte robot");
    await click(el, "migration_repair_run");
    expect(targetOf(home.file.dreame_control_matin)).toBe("vacuum.robot");
    expect(text(el)).not.toContain("Matin");
    expect(text(el)).toContain("Alerte robot");
  });

  it("commencée dans un autre navigateur : ce qui reste est cherché dans toutes les automatisations de HA", async () => {
    const { el } = await interrupted();
    localStorage.clear();
    // Home Assistant arrêté au milieu : son plan enregistré est encore entier.
    home.plan = () => ({ available: true, resume: true, source_title: "Dreame Vacuum", renames: [VACUUM, BATTERY], unmatched: [] });
    home.run = () => {
      rename(BATTERY);
      return { renamed: 2, failed: [] };
    };
    el.remove();
    const { el: other } = await mount();
    await click(other, "migration_run");
    expect(text(other)).toContain("Matin");
  });
});

describe("ce qui reste à faire après la bascule", () => {
  it("à changer à la main (déclencheur sur l'appareil Dreame Vacuum) : nommée avant, après, et au retour, jusqu'à « Ignorer »", async () => {
    const { el } = await mount();
    expect(text(el)).toContain("Alerte robot");
    await click(el, "migration_run");
    expect(text(el)).toContain(fr("migration_automations_done", { count: 1, failed: 0, manual: 1 }));
    expect(text(el)).toContain("Alerte robot");
    expect(targetOf(home.file.dreame_control_matin)).toBe("vacuum.robot");
    el.remove();
    const { el: back } = await mount();
    expect(text(back)).toContain("Alerte robot");
    expect(text(back)).not.toContain("Matin");
    await click(back, "migration_repair_dismiss");
    expect(back.hasAttribute("hidden")).toBe(true);
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("tout est corrigé : rien à garder ni à montrer au retour", async () => {
    delete home.file.alerte;
    const { el } = await mount();
    await click(el, "migration_run");
    expect(text(el)).toContain(fr("migration_automations_done", { count: 1, failed: 0, manual: 0 }));
    expect(loadPendingFix("e1")).toBeUndefined();
    el.remove();
    const { el: back } = await mount();
    expect(back.hasAttribute("hidden")).toBe(true);
  });

  it.each([
    ["mise à jour", true],
    ["qui ne visait pas Dreame Vacuum", false],
  ])("programmation %s : Planning prévenu, ou non", async (_what, concerned) => {
    if (!concerned) delete home.file.dreame_control_matin;
    const told = vi.fn();
    window.addEventListener(SCHEDULES_CHANGED, told);
    try {
      const { el } = await mount();
      await click(el, "migration_run");
      expect(text(el)).toContain("Bascule terminée");
    } finally {
      window.removeEventListener(SCHEDULES_CHANGED, told);
    }
    expect(told).toHaveBeenCalledTimes(concerned ? 1 : 0);
  });

  it("programmation que Home Assistant n'a pas pu enregistrer : reproposée tout de suite, puis corrigée", async () => {
    delete home.file.alerte;
    const { el, callApi } = await mount();
    const save = callApi.getMockImplementation()!;
    callApi.mockImplementation((method, ...rest) => (method === "POST" ? Promise.reject({ status_code: 500 }) : save(method, ...rest)));
    await click(el, "migration_run");
    expect(text(el)).toContain(fr("migration_automations_done", { count: 0, failed: 1, manual: 0 }));
    callApi.mockImplementation(save);
    await click(el, "migration_repair_run");
    expect(targetOf(home.file.dreame_control_matin)).toBe("vacuum.robot");
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("programmation définie dans un paquet YAML : listée avec ses changements, sans bouton qui échouerait toujours", async () => {
    delete home.file.alerte;
    const { el, callApi } = await mount();
    callApi.mockImplementation(() => Promise.reject({ status_code: 404 }));
    await click(el, "migration_run");
    expect(text(el)).toContain(fr("migration_automations_done", { count: 0, failed: 0, manual: 1 }));
    expect(el.shadowRoot!.querySelector(".todo")!.textContent).toContain("Matin");
    expect(el.shadowRoot!.querySelector(".todo")!.textContent).toContain("vacuum.robot_2 → vacuum.robot");
    expect(buttonText(el.shadowRoot!, fr("migration_repair_run"))).toBeUndefined();
  });

  it("« Ignorer » alors qu'une automatisation est illisible : proposée dès qu'elle peut être lue", async () => {
    home.file.le_soir = start("le_soir", "Le soir", VACUUM.from);
    home.unreadable.add("le_soir");
    const { el } = await mount();
    await click(el, "migration_run");
    await click(el, "migration_repair_dismiss");
    // Le compte rendu de la bascule reste, sans la liste ignorée.
    expect(text(el)).toContain("Bascule terminée");
    expect(text(el)).not.toContain("Alerte robot");
    el.remove();
    home.unreadable.clear();
    const { el: back } = await mount();
    expect(back.shadowRoot!.querySelector(".todo")!.textContent).toContain("Le soir");
    await click(back, "migration_repair_dismiss");
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("tout a été ignoré et tout est lu : les automatisations de HA ne sont plus relues à chaque affichage", async () => {
    home.file.lampe = start("lampe", "Lampe", "light.salon");
    home.unreadable.add("lampe");
    const { el } = await mount();
    await click(el, "migration_run");
    await click(el, "migration_repair_dismiss");
    expect(loadPendingFix("e1")).toBeDefined();
    el.remove();
    home.unreadable.clear();
    const { el: back } = await mount();
    expect(back.hasAttribute("hidden")).toBe(true);
    expect(loadPendingFix("e1")).toBeUndefined();
  });

  it("renommage pas fait : ce qui vise encore l'ancien identifiant n'est pas à corriger", async () => {
    delete home.file.alerte;
    home.run = () => ({ renamed: 1, failed: [{ entity: VACUUM.from, error: "pris" }] });
    const { el } = await mount();
    await click(el, "migration_run");
    expect(targetOf(home.file.dreame_control_matin)).toBe("vacuum.robot_2");
    expect(text(el)).not.toContain("Matin");
  });

  it("la carte de correction ne parle plus de la bascule au futur", async () => {
    home.run = () => {
      [VACUUM, BATTERY].forEach(rename);
      return lost();
    };
    const { el, cutAndBack } = await mount();
    await click(el, "migration_run");
    await cutAndBack();
    expect(text(el)).toContain("Matin");
    expect(text(el)).toContain(fr("migration_repair_title"));
    expect(text(el)).not.toContain("la bascule les mettra à jour");
  });
});
