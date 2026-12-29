// @vitest-environment happy-dom
// Carte Agenda : prochain départ publié par le serveur (capteur « Prochain nettoyage », le même
// pour tous les utilisateurs), dernier nettoyage, ouverture des onglets.

import { afterEach, beforeAll, describe, expect, it } from "vitest";
import type { HassEntity } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/agenda-card";
import type { DcAgendaCard } from "../../src/views/agenda-card";
import { entity, fakeDevice, fakeHass, FR, fr } from "./fake-hass";
import { settle } from "./helpers";

const NEXT = "sensor.robot_next_cleaning";
/** Lundi 14 décembre 2026, 10:00 à Paris. */
const MONDAY = "2026-12-14T09:00:00+00:00";

interface Options {
  /** Capteur « Prochain nettoyage » ; absent : désactivé dans Home Assistant. */
  next?: HassEntity;
  history?: Record<string, unknown>;
  admin?: boolean;
  vacuum?: string;
  sensors?: Record<string, string>;
}

const mount = async ({ next, history = {}, admin, vacuum = "docked", sensors = { next_cleaning: NEXT, cleaning_history: "sensor.robot_history" } }: Options = {}) => {
  const fake = fakeHass({ admin, states: [entity("vacuum.robot", vacuum), entity("sensor.robot_history", "", history), ...(next ? [next] : [])] });
  Object.assign(fake.hass, { locale: { language: "fr", time_format: "24", time_zone: "server" }, config: { time_zone: "Europe/Paris" } });
  const el = document.createElement("dc-agenda-card") as DcAgendaCard;
  Object.assign(el, { hass: fake.hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" }, sensor: sensors }) });
  document.body.append(el);
  await settle(el);
  return { el, ...fake };
};
const values = (el: DcAgendaCard) => [...el.shadowRoot!.querySelectorAll(".row .value")].map((v) => v.textContent!.trim());

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
});

describe("prochain nettoyage", () => {
  it.each([true, false])("date et programmation du capteur ; aucune automatisation lue (administrateur : %s)", async (admin) => {
    const { el, hass, callWS, callApi } = await mount({ admin, next: entity(NEXT, MONDAY, { schedule: "Nettoyage quotidien" }) });
    expect(values(el)[0]).toBe("lundi 10:00 · Nettoyage quotidien");
    // Programmation modifiée : le capteur change, l'affichage suit aussitôt.
    el.hass = { ...hass, states: { ...hass.states, [NEXT]: entity(NEXT, "2026-12-15T17:30:00+00:00", { schedule: "Soir" }) } };
    await settle(el);
    expect(values(el)[0]).toBe("mardi 18:30 · Soir");
    expect(callWS).not.toHaveBeenCalled();
    expect(callApi).not.toHaveBeenCalled();
  });

  it("programmation enregistrée dans le robot : elle n'a pas de nom", async () => {
    const { el } = await mount({ next: entity(NEXT, MONDAY) });
    expect(values(el)[0]).toBe(`lundi 10:00 · ${fr("edit_robot_schedule")}`);
  });

  it("rien de prévu : « Aucun » ; capteur désactivé, absent ou indisponible : dit, pas « Aucun »", async () => {
    expect(values((await mount({ next: entity(NEXT, "unknown") })).el)[0]).toBe("Aucun");
    for (const opts of [{}, { sensors: {} }, { next: entity(NEXT, "unavailable") }]) {
      expect(values((await mount(opts)).el)[0]).toBe("Capteur désactivé ou indisponible");
    }
  });

  it("robot hors ligne : dit, pas « Aucun » ; une programmation de Home Assistant reste annoncée", async () => {
    const { el } = await mount({ vacuum: "unavailable", next: entity(NEXT, "unknown") });
    expect(values(el)).toEqual([fr("error_offline"), fr("error_offline")]);
    const { el: planned } = await mount({ vacuum: "unavailable", next: entity(NEXT, MONDAY, { schedule: "Matin" }) });
    expect(values(planned)[0]).toBe("lundi 10:00 · Matin");
  });
});

describe("dernier nettoyage et navigation", () => {
  it("date, surface et durée ; sans historique : « Aucun »", async () => {
    const history = { "0": { timestamp: Date.parse("2026-12-10T08:30:00Z") / 1000, cleaning_time: "40 min", cleaned_area: "39 m²" } };
    expect(values((await mount({ history })).el)[1]).toMatch(/^10 déc\..*09:30 · 39 m² · 40 min$/);
    expect(values((await mount()).el)[1]).toBe("Aucun");
  });

  it("chaque ligne ouvre son onglet ; un non-administrateur n'a pas de lien vers le Planning", async () => {
    const open = async (admin: boolean) => {
      const { el } = await mount({ admin });
      const opened: unknown[] = [];
      el.addEventListener("open-section", (e) => opened.push((e as CustomEvent).detail));
      for (const row of el.shadowRoot!.querySelectorAll<HTMLElement>(".row")) row.click();
      return opened;
    };
    expect(await open(true)).toEqual(["schedules", "history"]);
    expect(await open(false)).toEqual(["history"]);
  });
});
