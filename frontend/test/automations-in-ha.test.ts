// Automatisations écrites par le Planning : ce que Home Assistant en fait (modèle « pas deux fois par
// jour » : évalué par son moteur dans tests/test_schedule_templates.py).

import { describe, expect, it } from "vitest";
import { buildConfig, mergeConfig, newSchedule, parseConfig, type SimpleSchedule } from "../src/views/automations";

const targets = {
  vacuum: "vacuum.robot",
  suction: "select.robot_suction_level",
  history: "sensor.robot_cleaning_history",
  selects: {},
  switches: {},
};
const rooms = (patch: Partial<SimpleSchedule> = {}): SimpleSchedule => ({ ...newSchedule(), name: "Cuisine", mode: "rooms", rooms: [1, 2], repeats: 2, mapId: 3, ...patch });
const build = (s: SimpleSchedule) => buildConfig(s, targets, "dreame_control_x", "Robot") as Record<string, any>;
const byAlias = (list: any[], alias: string) => list.find((x) => x.alias === alias);

describe("automatisation écrite dans Home Assistant", () => {
  it("attendre que la maison soit vide : délai dépassé, le nettoyage est abandonné (HA continue par défaut)", () => {
    expect(byAlias(build(rooms({ presence: "wait" })).actions, "dc:wait_away").continue_on_timeout).toBe(false);
  });

  it("pièces remplacées par des zones nommées : les données ajoutées dans HA à l'ancienne action ne suivent pas (refusées par la nouvelle)", () => {
    const old = build(rooms());
    byAlias(old.actions, "dc:clean").data.suction_level = 3;
    // Même action : gardées.
    expect(byAlias(mergeConfig(old, build(rooms({ rooms: [4] }))).actions, "dc:clean").data).toEqual({ segments: [4], repeats: 2, suction_level: 3 });
    const named = mergeConfig(old, build(rooms({ mode: "named", rooms: [], namedZones: ["Canapé"] })));
    expect(byAlias(named.actions, "dc:clean")).toMatchObject({ action: "dreame_control.vacuum_clean_named_zone", data: { zone: ["Canapé"], repeats: 2 } });
    expect(byAlias(named.actions, "dc:clean").data).not.toHaveProperty("suction_level");
  });

  it("déclencheur et condition désactivés dans Home Assistant : le restent après un enregistrement depuis le Planning", () => {
    const config = build(
      rooms({ triggers: [{ kind: "state", entity: "binary_sensor.porte", to: "off", minutes: 5 }], conditions: [{ kind: "workday", entity: "binary_sensor.jour_ouvre" }] }),
    );
    const extras = (c: Record<string, any>) => [c.triggers.find((t: any) => t.id === "dc:state:0"), byAlias(c.conditions, "dc:if:workday:0")];
    for (const extra of extras(config)) extra.enabled = false;
    const saved = mergeConfig(config, build(parseConfig(config)!));
    expect(extras(saved).map((extra) => extra.enabled)).toEqual([false, false]);
  });
});
