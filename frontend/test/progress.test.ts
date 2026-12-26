// Progression du nettoyage : pièces prévues, pièce en cours, pièces terminées (suivies par
// l'intégration ou annoncées par le robot), surface restante ; rien hors nettoyage.

import { describe, expect, it } from "vitest";
import type { TaskInfo } from "../src/api";
import type { HassEntity } from "../src/ha-types";
import type { MapModel } from "../src/map/model";
import { ProgressTracker, withPasses } from "../src/views/progress";

const vac = (state: string, cleaned_area?: number, attributes: Record<string, unknown> = {}) =>
  ({ entity_id: "vacuum.robot", state, attributes: { cleaned_area, ...attributes } }) as unknown as HassEntity;
/** Nettoyage suivi par l'intégration, avec ses pièces terminées. */
const task = (done?: number[], area_at: number | null = null): TaskInfo => ({ repeats: 1, area_at, stall: 0, done });

/** Carte factice : pièce sous le robot = pièce dont l'abscisse (écran) est la plus proche. */
const model = (opts: { robotRoom?: number; active?: number[]; completed?: number[]; areas?: unknown[]; points?: unknown[]; empty?: boolean } = {}) =>
  ({
    empty: !!opts.empty,
    rooms: [
      { id: 1, name: "Salon", area: 20.4, x: 100 },
      { id: 2, name: "Cuisine", area: 10.2, x: 200 },
      { id: 3, name: "Chambre", area: 12, x: 300 },
      { id: 4, name: "Cachée", area: 50, x: 400, hidden: true },
    ],
    activeSegments: opts.active ?? [],
    activeAreas: opts.areas ?? [],
    activePoints: opts.points ?? [],
    completedSegments: opts.completed ?? [],
    robot: opts.robotRoom === undefined ? undefined : { x: opts.robotRoom * 100, y: 0 },
    toScreen: (x: number, y: number) => [x, y],
    roomAt: (sx: number) => (sx >= 100 && sx <= 400 ? sx / 100 : 0),
  }) as unknown as MapModel;

const states = (p: ReturnType<ProgressTracker["update"]>) => p!.rooms.map((r) => `${r.name}:${r.state}`);

describe("progression du nettoyage", () => {
  it("hors nettoyage, sans carte ou carte vide : rien", () => {
    const t = new ProgressTracker();
    expect(t.update(model(), vac("docked"))).toBeUndefined();
    expect(t.update(undefined, vac("cleaning"))).toBeUndefined();
    expect(t.update(model({ empty: true }), vac("cleaning"))).toBeUndefined();
    expect(t.update(model(), undefined)).toBeUndefined();
  });

  it("nettoyage complet : toutes les pièces visibles prévues, surface arrondie et ratio", () => {
    const p = new ProgressTracker().update(model({ robotRoom: 1 }), vac("cleaning", 10.6));
    expect(states(p)).toEqual(["Salon:current", "Cuisine:todo", "Chambre:todo"]);
    expect(p!.total).toBe(43);
    expect(p!.cleaned).toBe(10.6);
    expect(p!.ratio).toBeCloseTo(10.6 / 43);
  });

  it("pièces choisies : seules celles-ci ; ratio plafonné à 1", () => {
    const p = new ProgressTracker().update(model({ active: [2, 3] }), vac("cleaning", 30));
    expect(states(p)).toEqual(["Cuisine:todo", "Chambre:todo"]);
    expect(p!.total).toBe(22);
    expect(p!.ratio).toBe(1);
  });

  it("zone ou point : ni pièces ni ratio (surface de la maison sans rapport)", () => {
    for (const m of [model({ areas: [[[0, 0]]] }), model({ points: [[0, 0]] })]) {
      const p = new ProgressTracker().update(m, vac("cleaning", 2));
      expect(p).toEqual({ rooms: [], total: 0, cleaned: 2, ratio: undefined });
    }
  });

  it("pièces terminées : celles suivies par l'intégration (page ouverte en cours de route), et celles annoncées avec la carte", () => {
    expect(states(new ProgressTracker().update(model({ robotRoom: 3 }), vac("cleaning"), task([1, 2])))).toEqual(["Salon:done", "Cuisine:done", "Chambre:current"]);
    expect(states(new ProgressTracker().update(model({ robotRoom: 3, completed: [1] }), vac("cleaning"), task([2])))).toEqual(["Salon:done", "Cuisine:done", "Chambre:current"]);
    // Le robot repasse dans une pièce déjà terminée : c'est la pièce en cours.
    expect(states(new ProgressTracker().update(model({ robotRoom: 1 }), vac("paused"), task([1])))).toEqual(["Salon:current", "Cuisine:todo", "Chambre:todo"]);
  });

  it("recharge ou lavage au milieu de la tâche : progression gardée, aucune pièce en cours", () => {
    const t = new ProgressTracker();
    const started = { started: true };
    const before = t.update(model({ robotRoom: 2 }), vac("cleaning", 21, started), task([1]))!;
    expect(states(before)).toEqual(["Salon:done", "Cuisine:current", "Chambre:todo"]);
    for (const at of [vac("returning", 21, started), vac("docked", 21, started), vac("cleaning", 21, { ...started, docked: true })]) {
      const p = t.update(model({ robotRoom: 1 }), at, task([1]));
      expect(states(p)).toEqual(["Salon:done", "Cuisine:todo", "Chambre:todo"]);
      expect(p!.ratio).toBe(before.ratio);
    }
  });

  it("tâche finie (« started » faux) : rien, même en erreur à la base ou pendant un lavage ; cartographie : rien", () => {
    const over = { started: false, docked: true };
    for (const state of ["docked", "returning", "error", "cleaning"]) expect(new ProgressTracker().update(model(), vac(state, 42, over))).toBeUndefined();
    expect(new ProgressTracker().update(model(), vac("docked", 0, { started: true, mapping: true }))).toBeUndefined();
  });

  it("nouveau nettoyage sans arrêt (temps reparti de zéro) : les pièces du précédent ne sont plus cochées, même avant la nouvelle carte", () => {
    const t = new ProgressTracker();
    const at = (minutes: number) => vac("cleaning", minutes, { started: true, cleaning_time: minutes });
    const previous = model({ robotRoom: 3, completed: [1] });
    expect(states(t.update(previous, at(25), task([1, 2], 24)))).toEqual(["Salon:done", "Cuisine:done", "Chambre:current"]);
    expect(states(t.update(previous, at(0), task([1, 2], 24)))).toEqual(["Salon:todo", "Cuisine:todo", "Chambre:current"]);
    expect(states(t.update(model({ robotRoom: 1 }), at(5), task(undefined, 5)))).toEqual(["Salon:current", "Cuisine:todo", "Chambre:todo"]);
  });

  it("robot hors des pièces : aucune en cours", () => {
    const p = new ProgressTracker().update(model({ robotRoom: 0 }), vac("cleaning"));
    expect(states(p)).toEqual(["Salon:todo", "Cuisine:todo", "Chambre:todo"]);
  });
});

describe("plusieurs passages (relevés réels, D10 Plus)", () => {
  const cleaning = (minutes: number, cleaned: number) =>
    ({ entity_id: "vacuum.robot", state: "cleaning", attributes: { cleaned_area: cleaned, cleaning_time: minutes } }) as unknown as HassEntity;
  /** Carte : Séjour 20,6 m² et Cuisine 19,8 m² ; pièces prévues `active`. */
  const home = (active: number[]) =>
    ({
      ...model({ active }),
      rooms: [
        { id: 1, name: "Séjour", area: 20.6, x: 100 },
        { id: 2, name: "Cuisine", area: 19.8, x: 200 },
      ],
    }) as unknown as MapModel;
  const run = (active: number[], minutes: number, cleaned: number, task: TaskInfo | null) =>
    new ProgressTracker().update(home(active), cleaning(minutes, cleaned), task)!;

  // 13/12 : Cuisine, 3 passages ; 19 m² atteints à 15 min, puis figés jusqu'à la fin (36 min).
  it("une pièce, 3 passages : « passage 1/3 » à la surface, puis 2/3 et 3/3 au temps, sans rester bloqué", () => {
    const start = run([2], 10, 13, { repeats: 3, area_at: 10, stall: 0 });
    expect([start.pass, start.passes]).toEqual([1, 3]);
    expect(start.ratio).toBeCloseTo(13 / 20 / 3);
    const mid = run([2], 26, 19, { repeats: 3, area_at: 15, stall: 0 });
    expect(mid.pass).toBe(2);
    expect(mid.ratio!).toBeGreaterThan(0.55);
    const end = run([2], 36, 19, { repeats: 3, area_at: 15, stall: 0 });
    expect(end.pass).toBe(3);
    expect(end.ratio!).toBeGreaterThan(0.85);
    expect(end.ratio!).toBeLessThanOrEqual(0.99);
    // Avant la correction : ~95 % dès 15 min, jusqu'au bout.
    expect(mid.ratio!).toBeLessThan(end.ratio!);
  });

  // 12/12 : Séjour puis Cuisine, 2 passages chacune (passages pièce par pièce).
  it("deux pièces, 2 passages faits pièce par pièce : avance avec le temps figé, « 2 passages » sans passage en cours", () => {
    // 34 min : Séjour fini (21 m² à 23 min), 2e passage du Séjour en cours ; un écart de 4 min au 1er passage (3 min figées).
    const mid = run([1, 2], 34, 21, { repeats: 2, area_at: 23, stall: 3 });
    expect(mid.passes).toBe(2);
    expect(mid.pass).toBeUndefined();
    expect(mid.ratio!).toBeGreaterThan(0.45);
    expect(mid.ratio!).toBeLessThan(0.6);
    // 60 min : Cuisine faite (39 m² à 48 min), son 2e passage presque fini ; Séjour : 11 min figées.
    const end = run([1, 2], 60, 39, { repeats: 2, area_at: 48, stall: 14 });
    expect(end.ratio!).toBeGreaterThan(0.95);
    expect(end.ratio!).toBeLessThanOrEqual(0.99);
  });

  it("minute par minute (13/12 et 12/12) : le pourcentage ne recule jamais, et finit près de 100 %", () => {
    const replay = (active: number[], repeats: number, series: Array<[number, number]>, end: number) => {
      const tracker = new ProgressTracker();
      const seen: number[] = [];
      let area = 0;
      let areaAt: number | null = null;
      let stall = 0;
      for (let minute = 0; minute <= end; minute++) {
        // Même relevé que le serveur : écart de plus de 2 min sans hausse = temps figé.
        for (const [m, a] of series) {
          if (m !== minute || a <= area) continue;
          const gap = minute - (areaAt ?? 0);
          if (area > 0 && gap > 2) stall += gap - 1;
          areaAt = minute;
          area = a;
        }
        seen.push(tracker.update(home(active), cleaning(minute, area), { repeats, area_at: areaAt, stall })!.ratio!);
      }
      return seen;
    };
    const kitchen = replay([2], 3, [[1, 1], [2, 3], [4, 5], [6, 10], [7, 11], [9, 13], [11, 15], [13, 17], [14, 18], [15, 19]], 36);
    const both = replay(
      [1, 2],
      2,
      [[2, 4], [5, 8], [7, 11], [9, 12], [11, 15], [13, 16], [15, 17], [17, 18], [21, 19], [23, 21], [35, 23], [36, 25], [38, 28], [40, 32], [43, 35], [45, 37], [47, 38], [48, 39]],
      61,
    );
    for (const seen of [kitchen, both]) {
      seen.forEach((r, i) => expect(r).toBeGreaterThanOrEqual(seen[Math.max(0, i - 1)]));
      expect(seen[seen.length - 1]).toBeGreaterThan(0.9);
    }
  });

  it("suivi d'un nettoyage précédent (temps reparti de zéro) : ignoré, pourcentage repris à la surface", () => {
    const tracker = new ProgressTracker();
    expect(tracker.update(home([2]), cleaning(36, 19), { repeats: 3, area_at: 15, stall: 0 })!.ratio!).toBeGreaterThan(0.9);
    // Nouveau nettoyage : temps à 1 min, la carte (et son suivi) pas encore renvoyée.
    expect(tracker.update(home([2]), cleaning(1, 1), { repeats: 3, area_at: 15, stall: 0 })!.ratio).toBeCloseTo(1 / 20);
  });

  it("passages inconnus (lancé depuis l'appli) : « passage supplémentaire » quand la surface est figée depuis 5 min, pourcentage gardé", () => {
    const extra = run([2], 40, 19, { repeats: null, area_at: 34 });
    expect(extra.extraPass).toBe(true);
    expect(extra.ratio).toBeCloseTo(19 / 20);
    // Écart de 4 min en plein premier passage (relevé du 12/12) : pas de faux passage supplémentaire.
    expect(run([1], 21, 17, { repeats: null, area_at: 17 }).extraPass).toBeUndefined();
  });

  it("un seul passage, sans suivi (ancienne intégration) ou temps inconnu : pourcentage à la surface, comme avant", () => {
    expect(run([2], 20, 19, { repeats: 1, area_at: 15 }).ratio).toBeCloseTo(0.95);
    expect(run([2], 20, 19, { repeats: 1, area_at: 15 }).passes).toBeUndefined();
    expect(run([2], 20, 19, null).ratio).toBeCloseTo(0.95);
    const noTime = new ProgressTracker().update(home([2]), { entity_id: "vacuum.robot", state: "cleaning", attributes: { cleaned_area: 19 } } as unknown as HassEntity, { repeats: 3, area_at: 15 })!;
    expect(noTime.ratio).toBeCloseTo(0.95);
  });

  it("robot plus lent que prévu : jamais 100 % avant la fin", () => {
    // Surface couverte et temps largement écoulé : l'estimation seule donnerait 100 %.
    const late = withPasses({ rooms: [], total: 20, cleaned: 20 }, 90, { repeats: 3, area_at: 15, stall: 0 });
    expect(late.ratio).toBe(0.99);
  });
});
