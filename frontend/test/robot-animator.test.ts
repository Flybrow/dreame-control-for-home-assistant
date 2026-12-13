// Animation du robot entre deux positions reçues : interpolation, plus court chemin pour la
// rotation, saut non animé, même cible ignorée, retour dans la page, trajet affiché.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { MapModel, Pose } from "../src/map/model";
import { RobotAnimator } from "../src/map/robot-animator";

let now = 0;
let frames: Array<() => void> = [];
const model = (robot: Pose | null, pathPoints = 0) => ({ robot, path: [{ points: new Array(pathPoints * 2).fill(0) }] }) as unknown as MapModel;
/** Image suivante, à l'heure `at` (ms). */
const frame = (at: number) => {
  now = at;
  const pending = frames;
  frames = [];
  for (const f of pending) f();
};

beforeEach(() => {
  now = 1000;
  frames = [];
  vi.spyOn(performance, "now").mockImplementation(() => now);
  vi.stubGlobal("requestAnimationFrame", (f: () => void) => (frames.push(f), frames.length));
  vi.stubGlobal("cancelAnimationFrame", () => (frames = []));
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("RobotAnimator", () => {
  it("première position (ou autre carte) : posé, pas animé", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    anim.update(model({ x: 0, y: 0, angle: 0 }));
    expect(anim.pose).toEqual({ x: 0, y: 0, angle: 0 });
    expect(anim.animating).toBe(false);
    anim.update(model({ x: 500, y: 0, angle: 0 }));
    expect(anim.pose).toEqual({ x: 500, y: 0, angle: 0 });
    expect(frames).toHaveLength(0);
  });

  it("nouvelle position du même étage : glisse jusqu'à elle, trajet arrêté au robot puis complet", () => {
    const onFrame = vi.fn();
    const done = vi.fn();
    const anim = new RobotAnimator(onFrame, done);
    const prev = model({ x: 0, y: 0, angle: 0 }, 7);
    anim.update(prev);
    anim.update(model({ x: 1000, y: 0, angle: 90 }), prev);
    expect(anim.animating).toBe(true);
    // Trajet affiché : les points de l'image précédente.
    expect(anim.pathShown).toBe(7);
    // Durée par défaut : 2,5 s ; à mi-parcours, le robot est à mi-chemin.
    frame(1000 + 1250);
    expect(anim.pose).toEqual({ x: 500, y: 0, angle: 45 });
    expect(onFrame).toHaveBeenCalledOnce();
    frame(1000 + 2500);
    expect(anim.pose).toEqual({ x: 1000, y: 0, angle: 90 });
    expect(anim.animating).toBe(false);
    expect(anim.pathShown).toBe(Infinity);
    expect(done).toHaveBeenCalledOnce();
    expect(frames).toHaveLength(0);
  });

  it("rotation par le plus court chemin (350° → 10° : +20°, pas -340°)", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    const prev = model({ x: 0, y: 0, angle: 350 });
    anim.update(prev);
    anim.update(model({ x: 100, y: 0, angle: 10 }), prev);
    frame(1000 + 5000);
    expect(anim.pose!.angle).toBe(370);
  });

  it("saut (relocalisation, plus de 3 m) : posé sans glisser", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    const prev = model({ x: 0, y: 0, angle: 0 });
    anim.update(prev);
    anim.update(model({ x: 3500, y: 0, angle: 0 }), prev);
    expect(anim.pose).toEqual({ x: 3500, y: 0, angle: 0 });
    expect(anim.animating).toBe(false);
  });

  it("même cible reçue de nouveau : l'animation en cours n'est pas relancée", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    const prev = model({ x: 0, y: 0, angle: 0 });
    anim.update(prev);
    anim.update(model({ x: 1000, y: 0, angle: 0 }), prev);
    frame(1500);
    const pose = anim.pose;
    anim.update(model({ x: 1000, y: 0, angle: 0 }), prev);
    expect(anim.pose).toBe(pose);
    expect(frames).toHaveLength(1);
  });

  it("cap passant ±180° puis même position reçue de nouveau : pas de nouvelle animation", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    const prev = model({ x: 0, y: 0, angle: 170 });
    anim.update(prev);
    // 170° → -170° : le plus court chemin passe par 180° (angle mémorisé déroulé : 190°).
    anim.update(model({ x: 1000, y: 0, angle: -170 }), prev);
    frame(1000 + 2500);
    expect(anim.animating).toBe(false);
    anim.update(model({ x: 1000, y: 0, angle: -170 }), prev);
    expect(anim.animating).toBe(false);
    expect(frames).toHaveLength(0);
    // Pendant l'animation aussi : même cible à 360° près, pas relancée.
    anim.update(model({ x: 2000, y: 0, angle: -170 }), prev);
    frame(1000 + 2600);
    const pose = anim.pose;
    anim.update(model({ x: 2000, y: 0, angle: 190 }), prev);
    expect(anim.pose).toBe(pose);
  });

  it("carte retirée puis remise dans la page pendant l'animation : robot posé à sa cible", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    const prev = model({ x: 0, y: 0, angle: 0 }, 3);
    anim.update(prev);
    anim.update(model({ x: 1000, y: 0, angle: 0 }), prev);
    anim.stop();
    expect(frames).toHaveLength(0);
    anim.resume();
    expect(anim.pose).toEqual({ x: 1000, y: 0, angle: 0 });
    expect(anim.animating).toBe(false);
    expect(anim.pathShown).toBe(Infinity);
  });

  describe("suit le trajet réel entre deux positions", () => {
    /** Carte avec un robot et un trajet (points en mm, un seul tronçon). */
    const withPath = (robot: Pose, points: number[][]) => ({ robot, path: [{ type: 1, points: points.flat() }] }) as unknown as MapModel;
    const start = [[-500, 0], [0, 0]];

    it("virage : le robot passe par les points ajoutés au trajet (pas en diagonale), et le trajet affiché le suit", () => {
      const redraw = vi.fn();
      const anim = new RobotAnimator(vi.fn(), redraw);
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      // Le robot est allé à droite puis vers le haut : 2 points ajoutés au trajet.
      anim.update(withPath({ x: 1000, y: 1000, angle: 90 }, [...start, [1000, 0], [1000, 1000]]), prev);
      expect(anim.pathShown).toBe(2);
      // Mi-parcours (1 000 mm sur 2 000) : au coin, pas au milieu de la diagonale (500, 500).
      frame(1000 + 1250);
      expect(anim.pose!.x).toBeCloseTo(1000);
      expect(anim.pose!.y).toBeCloseTo(0);
      // Coin atteint : il prolonge le trajet, sans redessiner tout le trajet.
      expect(anim.pathShown).toBe(2);
      expect(anim.passed).toEqual([[1000, 0]]);
      expect(redraw).not.toHaveBeenCalled();
      // Aux trois quarts : sur le second tronçon.
      frame(1000 + 1875);
      expect(anim.pose!.x).toBeCloseTo(1000);
      expect(anim.pose!.y).toBeCloseTo(500);
      frame(1000 + 2500);
      expect(anim.pose).toEqual({ x: 1000, y: 1000, angle: 90 });
      expect(anim.pathShown).toBe(Infinity);
      expect(anim.passed).toEqual([]);
      expect(redraw).toHaveBeenCalledOnce();
    });

    it("demi-tour : le robot reste dans le sens de la bande, et tourne au bout (pas en avance)", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      // Bande vers l'est, 200 mm vers le haut, retour vers l'ouest : 2 200 mm en 2,5 s.
      anim.update(withPath({ x: 0, y: 200, angle: 180 }, [...start, [1000, 0], [1000, 200], [0, 200]]), prev);
      frame(1000 + (2500 * 800) / 2200); // 800 mm : encore sur la bande, loin du bout
      expect(anim.pose!.angle).toBeCloseTo(0);
      frame(1000 + (2500 * 1700) / 2200); // 1 700 mm : sur la bande retour
      expect(anim.pose!.angle).toBeCloseTo(180);
      frame(1000 + 2500);
      expect(anim.pose).toEqual({ x: 0, y: 200, angle: 180 });
    });

    it("angle annoncé sans rapport avec le dernier tronçon (autre convention) : rotation régulière", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      anim.update(withPath({ x: 1000, y: 1000, angle: -90 }, [...start, [1000, 0], [1000, 1000]]), prev);
      frame(1000 + 1250);
      expect(anim.pose!.angle).toBeCloseTo(-45);
    });

    it("plus de 60 points ajoutés (rattrapage) : ligne droite", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      const many = Array.from({ length: 61 }, (_, i) => [1000, i * 10]);
      anim.update(withPath({ x: 1000, y: 1000, angle: 0 }, [...start, ...many]), prev);
      frame(1000 + 1250);
      expect(anim.pose!.x).toBeCloseTo(500);
      expect(anim.pose!.y).toBeCloseTo(500);
    });

    it("nouvelle position après des points atteints : trajet dessiné jusqu'à eux, sans trou ni doublon", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      const mid = withPath({ x: 1000, y: 1000, angle: 90 }, [...start, [1000, 0], [1000, 1000]]);
      anim.update(mid, prev);
      frame(1000 + 1500); // 1 200 mm : coin (rang 3) atteint
      expect(anim.passed).toEqual([[1000, 0]]);
      now = 1000 + 1500;
      anim.update(withPath({ x: 0, y: 1000, angle: 180 }, [...start, [1000, 0], [1000, 1000], [0, 1000]]), mid);
      // Le coin est désormais dans le trajet dessiné ; la suite repart de la position affichée.
      expect(anim.pathShown).toBe(3);
      expect(anim.passed).toEqual([]);
      expect(anim.pose!.x).toBeCloseTo(1000);
      expect(anim.pose!.y).toBeCloseTo(200);
    });

    it("trajet remplacé (moins de points) : ligne droite", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      anim.update(withPath({ x: 1000, y: 1000, angle: 0 }, [[1000, 0]]), prev);
      frame(1000 + 1250);
      expect(anim.pose!.x).toBeCloseTo(500);
      expect(anim.pose!.y).toBeCloseTo(500);
    });

    it("points ajoutés loin du robot (plus de 3 m) : ligne droite", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      anim.update(withPath({ x: 1000, y: 1000, angle: 0 }, [...start, [9000, 0], [1000, 1000]]), prev);
      frame(1000 + 1250);
      expect(anim.pose!.x).toBeCloseTo(500);
      expect(anim.pose!.y).toBeCloseTo(500);
    });

    it("nouvelle position avant la fin : les points pas encore atteints restent à parcourir", () => {
      const anim = new RobotAnimator(vi.fn(), vi.fn());
      const prev = withPath({ x: 0, y: 0, angle: 0 }, start);
      anim.update(prev);
      const mid = withPath({ x: 1000, y: 1000, angle: 0 }, [...start, [1000, 0], [1000, 1000]]);
      anim.update(mid, prev);
      // Au quart (500 mm) : sur le premier tronçon, le coin (1000, 0) n'est pas encore atteint.
      frame(1000 + 625);
      expect(anim.pose!.x).toBeCloseTo(500);
      now = 1000 + 625;
      anim.update(withPath({ x: 0, y: 1000, angle: 0 }, [...start, [1000, 0], [1000, 1000], [0, 1000]]), mid);
      // Reste : 500 (vers le coin) + 1 000 + 1 000 = 2 500 mm. À 20 % : 500 mm, au coin.
      const dur = 0.6 * 2500 + 0.4 * 625;
      // Rien d'atteint encore sur le chemin interrompu : trajet dessiné inchangé.
      expect(anim.pathShown).toBe(2);
      const t = now;
      frame(t + dur * 0.2);
      expect(anim.pose!.x).toBeCloseTo(1000);
      expect(anim.pose!.y).toBeCloseTo(0);
      frame(t + dur * 0.6);
      expect(anim.pose!.x).toBeCloseTo(1000);
      expect(anim.pose!.y).toBeCloseTo(1000);
    });
  });

  it("durée suivant le rythme mesuré des positions (bornée entre 0,8 et 6 s)", () => {
    const anim = new RobotAnimator(vi.fn(), vi.fn());
    let prev = model({ x: 0, y: 0, angle: 0 });
    anim.update(prev);
    // Positions toutes les 100 ms : la durée descend vers le plancher de 0,8 s.
    for (let i = 1; i <= 20; i++) {
      now = 1000 + i * 100;
      const next = model({ x: i * 10, y: 0, angle: 0 });
      anim.update(next, prev);
      prev = next;
    }
    const start = now;
    frame(start + 799);
    expect(anim.animating).toBe(true);
    frame(start + 800);
    expect(anim.animating).toBe(false);
  });
});
