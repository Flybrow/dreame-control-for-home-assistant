// Lecture des automatisations du robot : droits (non-administrateur), provenance (fichier de
// l'éditeur de HA ou paquet YAML) et nombre de lectures du fichier.

import { describe, expect, it } from "vitest";
import type { DeviceInfo } from "../src/api";
import type { HomeAssistant } from "../src/ha-types";
import { buildConfig, listAllAutomations, listRobotAutomations, newSchedule } from "../src/views/automations";

const config = buildConfig({ ...newSchedule(), name: "Matin" }, { vacuum: "vacuum.robot" }, "dreame_control_a", "Robot");

/** `loaded` : configuration chargée par l'entité, si elle diffère de celle du fichier. */
const fakeHass = (opts: { admin: boolean; inFile: boolean; failure?: unknown; loaded?: Record<string, unknown> }) => {
  const calls: string[] = [];
  const hass = {
    user: { is_admin: opts.admin },
    states: { "automation.matin": { entity_id: "automation.matin", state: "on", attributes: { id: "dreame_control_a", friendly_name: "Matin" } } },
    callApi: async (method: string, path: string) => {
      calls.push(`${method} ${path}`);
      if (!opts.admin) throw { status_code: 401 };
      if (opts.failure) throw opts.failure;
      if (!opts.inFile) throw { status_code: 404 };
      return config;
    },
    callWS: async (msg: Record<string, unknown>) => {
      calls.push(`WS ${msg.type}`);
      if (msg.type === "search/related") return { automation: ["automation.matin"] };
      // Comme HA : automation/config est réservé aux administrateurs.
      if (msg.type === "automation/config") {
        if (!opts.admin) throw { code: "unauthorized", message: "Unauthorized" };
        return { config: opts.loaded ?? config };
      }
      throw new Error(`inattendu : ${msg.type}`);
    },
  } as unknown as HomeAssistant;
  return { hass, calls };
};

const device = { entry_id: "e", device_ids: ["d"], entities: {} } as unknown as DeviceInfo;

describe("lecture des automatisations", () => {
  it("non-administrateur : jamais l'API REST réservée (chaque 401 = connexion ratée pour HA)", async () => {
    const { hass, calls } = fakeHass({ admin: false, inFile: true });
    // Configuration des automatisations réservée aux administrateurs (comme dans HA) : aucune
    // commande, liste vide (le prochain départ vient du capteur « Prochain nettoyage »).
    expect(await listRobotAutomations(hass, device)).toEqual([]);
    expect(calls).toEqual([]);
  });

  it("administrateur : lue dans le fichier de l'éditeur, modifiable par l'éditeur simple", async () => {
    const { hass, calls } = fakeHass({ admin: true, inFile: true });
    const items = await listRobotAutomations(hass, device);
    expect(calls).toContain("GET config/automation/config/dreame_control_a");
    expect(items[0].simple).toBeDefined();
  });

  it("paquet YAML avec identifiant (absente du fichier) : « avancée », jamais réécrite (doublon)", async () => {
    const { hass } = fakeHass({ admin: true, inFile: false });
    const items = await listRobotAutomations(hass, device);
    expect(items[0].config).toEqual(config);
    expect(items[0].simple).toBeUndefined();
  });

  it("fichier illisible sur le moment (HA occupé, réseau coupé) : pas montrée « personnalisée »", async () => {
    for (const failure of [{ status_code: 500 }, new Error("réseau")]) {
      const { hass } = fakeHass({ admin: true, inFile: true, failure });
      const [item] = await listRobotAutomations(hass, device);
      expect(item.config).toEqual(config);
      expect(item.simple?.name).toBe("Matin");
    }
  });

  it("juste après un enregistrement (HA n'a pas encore rechargé) : la version du fichier l'emporte", async () => {
    const old = buildConfig({ ...newSchedule(), name: "Ancien nom" }, { vacuum: "vacuum.robot" }, "dreame_control_a", "Robot");
    const { hass } = fakeHass({ admin: true, inFile: true, loaded: old });
    const [item] = await listRobotAutomations(hass, device);
    expect(item.simple?.name).toBe("Matin");
  });

  it("automatisation personnalisée : le fichier, que HA relit en entier à chaque demande, n'est pas lu", async () => {
    const custom = { id: "dreame_control_a", alias: "À moi", triggers: [{ trigger: "sun", event: "sunset" }], actions: [{ action: "vacuum.start", target: { entity_id: "vacuum.robot" } }] };
    const { hass, calls } = fakeHass({ admin: true, inFile: true, loaded: custom });
    const [item] = await listRobotAutomations(hass, device);
    expect(item).toMatchObject({ id: "dreame_control_a", name: "Matin", config: custom });
    expect(item.simple ?? item.editable).toBeUndefined();
    expect(calls).toEqual(["WS search/related", "WS automation/config"]);
  });

  it("toutes les automatisations de HA (bascule) : configurations chargées seulement, aucun fichier lu", async () => {
    const { hass, calls } = fakeHass({ admin: true, inFile: true });
    expect(await listAllAutomations(hass)).toEqual([{ id: "dreame_control_a", name: "Matin", config }]);
    expect(calls).toEqual(["WS automation/config"]);
  });
});
