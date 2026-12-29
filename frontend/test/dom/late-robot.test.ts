// @vitest-environment happy-dom
// Deux robots, dont un démarre après l'autre (redémarrage de Home Assistant, robot lent à
// répondre) : le serveur ne le liste pas encore. Le panneau et la carte restent sur le robot
// choisi, ou y reviennent dès qu'il a démarré. La vue du robot est factice.

import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const stub = vi.hoisted(() => {
  const state = { unsaved: false };
  return {
    state,
    define: (tag: string) => {
      class StubView extends HTMLElement {
        hasUnsaved(): boolean {
          return state.unsaved;
        }
        confirmLeave(): boolean {
          return true;
        }
      }
      customElements.define(tag, StubView);
      return {};
    },
  };
});
vi.mock("../../src/update-check", () => ({ watchUpdates: () => undefined, unwatchUpdates: () => undefined }));
vi.mock("../../src/views/console-view", () => stub.define("dc-console-view"));
vi.mock("../../src/views/vacuum-view", () => stub.define("dc-vacuum-view"));

import type { DeviceInfo } from "../../src/api";
import "../../src/card/card";
import type { HassEntity, HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import "../../src/panel/panel";
import { settle } from "./helpers";
import { FR, entity, fakeDevice, fakeHass } from "./fake-hass";

type Host = HTMLElement & { hass?: HomeAssistant; updateComplete: Promise<unknown>; setConfig?(config: object): void };

const robot = (entry_id: string, name: string) => fakeDevice({ vacuum: { vacuum: `vacuum.${entry_id}` } }, { entry_id, name });
const SALON = robot("r1", "Salon");
const ETAGE = robot("r2", "Étage");
/** Aspirateur connu de HA dont l'intégration n'a pas encore démarré, puis le même en marche. */
const WAITING = entity("vacuum.r2", "unavailable", { restored: true });
const RUNNING = entity("vacuum.r2", "docked");

beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  // Seule l'heure est simulée : la liste n'est relue que quelques secondes après la précédente.
  vi.useFakeTimers({ toFake: ["Date"] });
});
afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
  localStorage.clear();
  stub.state.unsaved = false;
});

describe.each([
  { tag: "dreame-control-panel", key: "dreame_control.panel.device" },
  { tag: "dreame-control-card", key: "dreame_control.card.robot.default" },
])("$tag : un robot démarre après l'autre", ({ tag, key }) => {
  /** Hôte ouvert avec « Étage » choisi auparavant ; `served` : robots listés par le serveur. */
  const open = async (served: DeviceInfo[], etage: HassEntity) => {
    localStorage.setItem(key, "r2");
    const server = { list: served };
    const fake = fakeHass({ ws: { "dreame_control/devices": () => server.list } });
    const entities = Object.fromEntries(["r1", "r2"].map((id) => [`vacuum.${id}`, { entity_id: `vacuum.${id}`, platform: "dreame_control" }]));
    const host = document.createElement(tag) as Host;
    host.setConfig?.({ type: "custom:dreame-control-card" });
    /** Nouvel état d'« Étage », 20 s plus tard. */
    const update = async (state: HassEntity) => {
      vi.setSystemTime(Date.now() + 20_000);
      host.hass = { ...fake.hass, entities, states: { "vacuum.r1": entity("vacuum.r1", "docked"), "vacuum.r2": state } };
      await settle(host);
    };
    document.body.append(host);
    await update(etage);
    return { host, server, update, reconnect: fake.reconnect, callWS: fake.callWS };
  };
  const shown = (host: Host) => (host.shadowRoot!.querySelector("dc-console-view, dc-vacuum-view") as (HTMLElement & { device: DeviceInfo }) | null)?.device;
  const offered = (host: Host) => [...host.shadowRoot!.querySelectorAll('option, [role="tab"]')].map((o) => o.textContent!.trim());

  it("page déjà ouverte : elle reste sur le robot choisi, relu quand il a démarré", async () => {
    const { host, server, update, reconnect, callWS } = await open([SALON, ETAGE], RUNNING);
    expect(shown(host)?.entry_id).toBe("r2");
    server.list = [SALON];
    reconnect();
    await update(WAITING);
    expect(shown(host)?.entry_id).toBe("r2");
    expect(offered(host)).toEqual(["Salon", "Étage"]);
    // Robot hors ligne : la liste n'est pas redemandée tant que rien ne change.
    const reads = callWS.mock.calls.length;
    for (let i = 0; i < 5; i++) await update(WAITING);
    expect(callWS.mock.calls.length).toBe(reads);
    server.list = [SALON, { ...ETAGE, firmware: "4.3.9" }];
    await update(RUNNING);
    expect(shown(host)?.firmware).toBe("4.3.9");
  });

  it("page ouverte pendant le démarrage : l'autre robot en attendant, puis le robot choisi", async () => {
    const { host, server, update } = await open([SALON], WAITING);
    expect(shown(host)?.entry_id).toBe("r1");
    server.list = [SALON, ETAGE];
    await update(RUNNING);
    expect(shown(host)?.entry_id).toBe("r2");
    expect(offered(host)).toEqual(["Salon", "Étage"]);
  });

  it("modifications non enregistrées sur l'autre robot : la page n'en change pas toute seule", async () => {
    const { host, server, update } = await open([SALON], WAITING);
    stub.state.unsaved = true;
    server.list = [SALON, ETAGE];
    await update(RUNNING);
    expect(shown(host)?.entry_id).toBe("r1");
    expect(offered(host)).toEqual(["Salon", "Étage"]);
    // Choisi au sélecteur (abandon des modifications confirmé) : affiché.
    const select = host.shadowRoot!.querySelector("select");
    if (select) {
      select.value = "r2";
      select.dispatchEvent(new Event("change"));
    } else host.shadowRoot!.querySelectorAll<HTMLElement>('[role="tab"]')[1].click();
    await settle(host);
    expect(shown(host)?.entry_id).toBe("r2");
  });
});
