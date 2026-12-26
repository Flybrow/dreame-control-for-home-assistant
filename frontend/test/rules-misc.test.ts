// Petites règles d'interface : reprise d'une tâche, mention du fuseau horaire, noms des jours,
// dates et heures.

import { afterEach, describe, expect, it, vi } from "vitest";
import type { HassEntity, HomeAssistant } from "../src/ha-types";
import { formatDateTime, serverTimeZoneHint, weekdayNames } from "../src/views/format";
import { readFileSync } from "node:fs";
import { canResume, replacesTask, vacuumActions } from "../src/views/vacuum-actions";

const vac = (state: string, attributes: Record<string, unknown> = {}) => ({ entity_id: "vacuum.r", state, attributes }) as unknown as HassEntity;

describe("replacesTask (appui long pendant une tâche : confirmation)", () => {
  it("nettoyage en cours ou tâche en pause : remplacée", () => {
    expect(replacesTask(vac("cleaning"))).toBe(true);
    expect(replacesTask(vac("paused", { started: true }))).toBe(true);
  });
  it("à la base, sans tâche : rien à remplacer", () => {
    expect(replacesTask(vac("docked", { started: false }))).toBe(false);
    expect(replacesTask(undefined)).toBe(false);
  });
  it("branchée sur les actions de l'appui long", () => {
    const src = readFileSync(new URL("../src/views/hold-menu.ts", import.meta.url), "utf8");
    expect(src).toMatch(/replacesTask\(vac\) && !confirm\(t\("replace_task_confirm"\)\)/);
  });
});

describe("canResume", () => {
  it("en pause : reprend", () => expect(canResume(vac("paused"))).toBe(true));
  it("en erreur pendant une tâche : reprend", () => expect(canResume(vac("error", { started: true }))).toBe(true));
  it("en erreur sans tâche (à la base) : ne reprend pas, la sélection démarre", () => expect(canResume(vac("error", { started: false }))).toBe(false));
  it("au repos ou en nettoyage : rien à reprendre", () => {
    expect(canResume(vac("docked"))).toBe(false);
    expect(canResume(vac("cleaning", { started: true }))).toBe(false);
  });
});

describe("bouton principal « Reprendre »", () => {
  it("erreur à la base sans tâche : « Démarrer » (start lance un nettoyage complet, pas une reprise)", () => {
    expect(vacuumActions(vac("error", { started: false })).main.label).toBe("start");
  });
  it("pause ou erreur pendant une tâche : « Reprendre »", () => {
    expect(vacuumActions(vac("paused")).main.label).toBe("resume");
    expect(vacuumActions(vac("error", { started: true })).main.label).toBe("resume");
  });
  it("recharge à la base au milieu d'un nettoyage : « Reprendre », et « Arrêter » possible", () => {
    const recharging = vacuumActions(vac("docked", { started: true, charging: true }));
    expect(recharging.main).toMatchObject({ service: "start", label: "resume", enabled: true });
    expect(recharging.stop.enabled).toBe(true);
  });
  it("à la base sans tâche : « Démarrer », rien à arrêter ; robot injoignable : tout est grisé", () => {
    const docked = vacuumActions(vac("docked", { started: false, charging: true }));
    expect(docked.main.label).toBe("start");
    expect(docked.stop.enabled).toBe(false);
    expect(vacuumActions(vac("docked")).stop.enabled).toBe(false);
    expect(vacuumActions(vac("unavailable")).stop.enabled).toBe(false);
  });
  it("cartographie (que Home Assistant dit « à la base ») : rien à reprendre, mais « Arrêter » et « Base » possibles", () => {
    const mapping = vacuumActions(vac("docked", { started: true, mapping: true }));
    expect(mapping.main.label).toBe("start");
    expect(mapping.stop.enabled).toBe(true);
    expect(mapping.dock).toEqual({ visible: true, enabled: true });
    // Vraiment à la base : « Base » masqué, recharge au milieu d'un nettoyage comprise.
    expect(vacuumActions(vac("docked", { started: true, mapping: false })).dock.visible).toBe(false);
  });
  it("le bandeau d'erreur décide aussi avec canResume (pas l'état seul)", () => {
    // Composant Lit non rendu sous Node : on vérifie qu'il s'appuie sur la même règle.
    const src = readFileSync(new URL("../src/views/error-banner.ts", import.meta.url), "utf-8");
    expect(src).toMatch(/const resumable = !!vacuum && canResume\(/);
  });
});

describe("serverTimeZoneHint", () => {
  const hass = (zone?: string) => ({ config: { time_zone: zone } }) as unknown as HomeAssistant;
  it("fuseaux différents : nom du fuseau de HA", () => expect(serverTimeZoneHint(hass("Europe/Paris"), "America/New_York")).toBe("Europe/Paris"));
  it("même fuseau ou inconnu : rien", () => {
    expect(serverTimeZoneHint(hass("Europe/Paris"), "Europe/Paris")).toBeUndefined();
    expect(serverTimeZoneHint(hass(undefined), "Europe/Paris")).toBeUndefined();
  });
});

describe("weekdayNames", () => {
  it("dans la langue de l'utilisateur, mis en forme une seule fois par langue", () => {
    const names = (language: string) => weekdayNames({ locale: { language } } as unknown as HomeAssistant);
    const format = vi.spyOn(Date.prototype, "toLocaleDateString");
    expect([names("en")[0], names("fr")[0], names("en")[6]]).toEqual(["Mon", "lun.", "Sun"]);
    expect(format).toHaveBeenCalledTimes(14);
    format.mockRestore();
  });
});

describe("formatDateTime", () => {
  const at = new Date("2026-12-26T16:30:00Z");
  const CLOCK = { hour: "2-digit", minute: "2-digit" } as const;
  const profile = (language: string, time_format?: string) =>
    ({ locale: { language, time_format, time_zone: "server" }, config: { time_zone: "Europe/Paris" } }) as unknown as HomeAssistant;
  const clock = (language: string, time_format?: string) => formatDateTime(profile(language, time_format), at, CLOCK).replace(/\s/g, " ");
  afterEach(() => vi.unstubAllGlobals());

  it("heure sur 12 ou 24 h : le choix du profil HA passe avant l'usage de la langue", () => {
    expect([clock("en"), clock("en", "language"), clock("en", "24")]).toEqual(["05:30 PM", "05:30 PM", "17:30"]);
    expect([clock("fr"), clock("fr", "language"), clock("fr", "12")]).toEqual(["17:30", "17:30", "05:30 PM"]);
    // « Système » : usage du navigateur, reconnu comme le fait HA.
    const system = new Date(2026, 0, 1, 22).toLocaleString().includes("10") ? "05:30 PM" : "17:30";
    expect([clock("en", "system"), clock("fr", "system")]).toEqual([system, system]);
    expect(formatDateTime(profile("en", "24"), at, { dateStyle: "medium", timeStyle: "short" })).toMatch(/17:30$/);
  });

  it("même texte que toLocaleString pour les formes utilisées ; date illisible : dite, sans erreur", () => {
    const forms: Intl.DateTimeFormatOptions[] = [
      { weekday: "long", ...CLOCK },
      { day: "numeric", month: "short", year: "numeric", ...CLOCK },
      { weekday: "long", day: "numeric", month: "long" },
      { dateStyle: "medium" },
      { dateStyle: "medium", timeStyle: "short" },
    ];
    for (const form of forms) expect(formatDateTime(profile("de"), at, form)).toBe(at.toLocaleString("de", { ...form, timeZone: "Europe/Paris" }));
    expect(formatDateTime(profile("fr"), new Date("?"), CLOCK)).toBe(new Date("?").toLocaleString());
  });

  it("un seul format créé par langue, fuseau et forme (lent, et demandé pour chaque nettoyage)", () => {
    let created = 0;
    class Counted extends Intl.DateTimeFormat {
      constructor(...args: ConstructorParameters<typeof Intl.DateTimeFormat>) {
        super(...args);
        created++;
      }
    }
    vi.stubGlobal("Intl", Object.create(Intl, { DateTimeFormat: { value: Counted } }));
    const days = [0, 1, 2].map((d) => formatDateTime(profile("nl"), at.getTime() / 1000 + d * 86_400, { weekday: "short", ...CLOCK }));
    expect(new Set(days).size).toBe(3);
    expect(created).toBe(1);
    formatDateTime(profile("nl", "12"), at, { weekday: "short", ...CLOCK });
    expect(created).toBe(2);
  });
});
