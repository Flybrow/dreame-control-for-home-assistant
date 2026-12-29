// Fonctions d'accès partagées : noms de pièces selon l'étage, messages d'erreur.

import { beforeAll, describe, expect, it } from "vitest";
import { type DeviceInfo, devicesStale, errorCode, errorText, isDisplayedFloorSelected, keepStarting, roomNamesFor, uploadImage } from "../src/api";
import type { HassEntity, HomeAssistant } from "../src/ha-types";
import { fr } from "../src/i18n/fr";
import { loadLanguage } from "../src/i18n";

const vacuum = {
  entity_id: "vacuum.robot",
  state: "docked",
  attributes: {
    selected_map: "Maison",
    selected_map_id: 3,
    rooms: { Maison: [{ id: 1, name: "Cuisine" }], Étage: [{ id: 1, name: "Chambre" }] },
  },
} as unknown as HassEntity;

describe("roomNamesFor", () => {
  it("carte de l'étage sélectionné : noms traduits de l'aspirateur", () => {
    // Carte en direct 17, enregistrée 3 (cas réel) : c'est l'étage sélectionné.
    expect(roomNamesFor({ map_id: 17, saved_map_id: 3 }, { "1": "Kitchen" }, vacuum)).toEqual({ "1": "Cuisine" });
  });

  it("autre étage : jamais les noms de l'étage sélectionné", () => {
    expect(roomNamesFor({ map_id: 5, saved_map_id: 5 }, { "1": "Bedroom" }, vacuum)).toEqual({ "1": "Bedroom" });
  });

  it("saved_map_id = 0 : l'étage est la carte elle-même", () => {
    expect(roomNamesFor({ map_id: 3, saved_map_id: 0 }, { "1": "Kitchen" }, vacuum)).toEqual({ "1": "Cuisine" });
  });

  it("sans aspirateur : noms du serveur", () => {
    expect(roomNamesFor({ map_id: 3 }, { "1": "Kitchen" }, undefined)).toEqual({ "1": "Kitchen" });
  });
});

describe("errorText", () => {
  const hass = { language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant;
  // Français chargé à la demande (comme dans l'interface, avant tout affichage).
  beforeAll(() => loadLanguage(hass));

  it("message d'une erreur WebSocket", () => {
    expect(errorText({ code: "failed", message: "Boom" })).toBe("Boom");
  });

  it("rejet de hass.callApi (sans message) : jamais « [object Object] »", () => {
    const text = errorText({ error: "Bad Request", status_code: 400, body: { message: "Message malformed" } });
    expect(text).toBe("Message malformed");
    expect(errorText({ error: "Unauthorized", status_code: 401 })).not.toContain("[object");
  });

  it("« other_floor » a son propre message, distinct de « other_map »", () => {
    const floor = errorText({ code: "other_floor", message: "x" }, hass);
    const map = errorText({ code: "other_map", message: "x" }, hass);
    // Valeurs traduites exactes : un code non traduit (ou mal aiguillé) ferait échouer le test.
    expect(floor).toBe(fr.error_other_floor);
    expect(map).toBe(fr.error_other_map);
  });

  it("codes connus traduits quand hass est fourni", () => {
    expect(errorText({ code: "offline", message: "The robot is offline" }, hass)).toBe(fr.error_offline);
    // Carte pas encore chargée (démarrage de HA) : édition refusée par le serveur.
    expect(errorText({ code: "map_unavailable", message: "Map not loaded" }, hass)).toBe(fr.error_map_unavailable);
  });

  it("écriture partielle : phrase traduite ET détail du serveur (ce qui est déjà appliqué)", () => {
    const text = errorText({ code: "partial", message: "applied: carpets; failed: furnitures" }, hass);
    expect(text).toContain("partie");
    expect(text).toContain("applied: carpets; failed: furnitures");
  });

  it("échec de sauvegarde : motif du robot gardé", () => {
    expect(errorText({ code: "backup_failed", message: "map_backup_in_progress" }, hass)).toContain("map_backup_in_progress");
  });

  it("liste des versions changée : message traduit", () => {
    expect(errorText({ code: "recovery_changed", message: "Recovery list changed" }, hass)).not.toBe("Recovery list changed");
  });
});

describe("liaison à Home Assistant coupée", () => {
  /** Ce que rejettent home-assistant-js-websocket (demande en cours, puis demande faite pendant la coupure) et hass.callApi. */
  const LOST: Array<[string, unknown]> = [
    ["demande en cours", { type: "result", success: false, error: { code: 3, message: "Connection lost" } }],
    ["demande faite pendant la coupure", 3],
    ["requête HTTP", { error: "Request error", status_code: undefined, body: undefined }],
  ];

  it.each(LOST)("%s : dite en clair, dans la langue de l'utilisateur", async (_name, err) => {
    const hass = { language: "fr" } as unknown as HomeAssistant;
    await loadLanguage(hass);
    expect(errorCode(err)).toBe("connection_lost");
    expect(errorText(err, hass)).toBe(fr.error_connection_lost);
  });

  it("autre erreur : son code à elle", () => {
    expect(errorCode({ code: "offline", message: "x" })).toBe("offline");
    expect(errorCode({ error: "Response error: 500", status_code: 500 })).toBeUndefined();
    expect(errorCode(undefined)).toBeUndefined();
  });
});

describe("envoi d'une image", () => {
  const send = (error: unknown) =>
    uploadImage({ fetchWithAuth: () => Promise.reject(error) } as unknown as HomeAssistant, new Blob(["image"]), "plan.png");

  it("Home Assistant injoignable : liaison perdue ; une autre erreur (session refusée) garde la sienne", async () => {
    await expect(send(new TypeError("Failed to fetch"))).rejects.toMatchObject({ code: "connection_lost" });
    await expect(send({ code: 2, message: "Invalid auth" })).rejects.toEqual({ code: 2, message: "Invalid auth" });
  });
});

describe("liste des robots, l'un démarre après l'autre", () => {
  const robot = (id: string, entry_id = id) => ({ entry_id, name: id, entities: { vacuum: { vacuum: `vacuum.${id}` } } }) as unknown as DeviceInfo;
  const r1 = robot("r1");
  const r2 = robot("r2");
  const running = { state: "docked", attributes: {} };
  /** Entité recréée par HA au démarrage, avant que son intégration ne soit prête. */
  const waiting = { state: "unavailable", attributes: { restored: true } };
  const entry = (entity_id: string, platform = "dreame_control") => [entity_id, { entity_id, platform }];
  /** HA avec r1 en marche, r2 dans l'état donné ; `known` : entités inscrites au registre. */
  const ha = (state?: object, known = [entry("vacuum.r1"), entry("vacuum.r2")]) =>
    ({
      states: { "vacuum.r1": running, "vacuum.autre": running, "sensor.r2_battery": running, ...(state && { "vacuum.r2": state }) },
      entities: Object.fromEntries([...known, entry("vacuum.autre", "dreame_vacuum"), entry("sensor.r2_battery")]),
    }) as unknown as HomeAssistant;

  it("absent de la liste : relue quand son aspirateur fonctionne, pas avant", () => {
    expect(devicesStale(ha(), [r1])).toBe(false);
    expect(devicesStale(ha(waiting), [r1])).toBe(false);
    expect(devicesStale(ha(running), [r1])).toBe(true);
    expect(devicesStale(ha(running), [r1, r2])).toBe(false);
  });

  it("déjà connu de la page : gardé à sa place, puis remplacé une fois démarré", () => {
    const list = keepStarting(ha(waiting), [r1], [r2, r1]);
    expect(list).toEqual([{ ...r2, starting: true }, r1]);
    expect(devicesStale(ha(waiting), list)).toBe(false);
    expect(devicesStale(ha(running), list)).toBe(true);
    expect(keepStarting(ha(running), [r2, r1], list)).toEqual([r2, r1]);
  });

  it("supprimé, désactivé ou réinstallé : pas gardé", () => {
    expect(keepStarting(ha(undefined, [entry("vacuum.r1")]), [r1], [r1, r2])).toEqual([r1]);
    const again = robot("r2", "autre entrée");
    expect(keepStarting(ha(running), [r1, again], [r1, r2])).toEqual([r1, again]);
  });
});

describe("isDisplayedFloorSelected", () => {
  const vac = (selected: unknown) => ({ entity_id: "vacuum.r", state: "docked", attributes: { selected_map_id: selected } }) as unknown as HassEntity;

  it("étage affiché = étage sélectionné : autorisé", () => {
    expect(isDisplayedFloorSelected(3, vac(3))).toBe(true);
    expect(isDisplayedFloorSelected(3, vac("3"))).toBe(true);
  });

  it("autre étage sélectionné sur le robot : refusé (l'amont basculerait le robot)", () => {
    expect(isDisplayedFloorSelected(3, vac(5))).toBe(false);
  });

  it("étage sélectionné ou affiché inconnu : rien à comparer", () => {
    expect(isDisplayedFloorSelected(3, vac(undefined))).toBe(true);
    expect(isDisplayedFloorSelected(undefined, vac(5))).toBe(true);
    expect(isDisplayedFloorSelected(3, undefined)).toBe(true);
  });
});
