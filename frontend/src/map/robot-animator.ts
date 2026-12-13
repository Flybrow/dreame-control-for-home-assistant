// Animation du robot entre deux positions reçues (le cloud n'en envoie qu'une toutes les
// 2 à 4 s) : le robot suit les points ajoutés au trajet depuis la position précédente (son
// chemin réel, virages compris), à vitesse régulière sur l'intervalle mesuré, tourné dans le
// sens du tronçon parcouru ; un saut (relocalisation, nouvelle carte) n'est pas animé.

import type { MapModel, Pose } from "./model";

/** Au-delà (mm), le robot est posé sans glisser. */
const JUMP_MM = 3000;
/** Au-delà, les points ajoutés au trajet ne sont pas suivis (trajet remplacé, rattrapage) : ligne droite. */
const MAX_NEW_POINTS = 60;
/** Le robot tourne vers le tronçon suivant sur la fin de chaque tronçon (mm). */
const TURN_MM = 150;
/** Écart toléré entre l'angle annoncé par le robot et le sens de son dernier tronçon (degrés). */
const HEADING_TOLERANCE = 60;
/** Tronçon assez long pour en tirer un sens fiable (mm). */
const MIN_HEADING_MM = 50;

/** Point du chemin suivi : rang du trajet atteint (`shown`), point du trajet ou non, orientation. */
interface Waypoint {
  x: number;
  y: number;
  shown: number;
  /** Point du trajet (sinon position du robot) : seuls ceux-là prolongent le trajet dessiné. */
  onPath: boolean;
  /** Orientation (degrés, déroulée) quand le robot repart de ce point. */
  angle: number;
}

interface Animation {
  route: Waypoint[];
  /** Distance cumulée (mm) jusqu'à chaque point du chemin. */
  cum: number[];
  to: Pose;
  /** Orientation dans le sens des tronçons (sinon rotation régulière sur tout le chemin). */
  follows: boolean;
  t0: number;
  dur: number;
}

/** Écart d'angle par le plus court chemin (degrés, -180 → 180). */
const turn = (from: number, to: number): number => ((((to - from) % 360) + 540) % 360) - 180;

/** Sens d'un déplacement (degrés, repère du robot : x vers la droite, y vers le haut). */
const heading = (a: { x: number; y: number }, b: { x: number; y: number }): number => (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI;

/** Nombre de points d'un trajet. */
const pathCount = (model: MapModel): number => model.path.reduce((n, l) => n + Math.floor(l.points.length / 2), 0);

/** Points du trajet à partir du rang `from` (tous les tronçons mis bout à bout). */
const pathPointsFrom = (model: MapModel, from: number): Array<[number, number]> => {
  const out: Array<[number, number]> = [];
  let index = 0;
  for (const line of model.path) {
    for (let i = 0; i + 1 < line.points.length; i += 2, index++) {
      if (index >= from) out.push([line.points[i], line.points[i + 1]]);
    }
  }
  return out;
};

export class RobotAnimator {
  /** Position affichée (interpolée pendant l'animation). */
  pose?: Pose;
  /** Points de trajet dessinés pendant l'animation (ceux déjà atteints au départ de l'animation). */
  pathShown = Infinity;
  /**
   * Points du trajet atteints depuis le départ de l'animation (mm) : prolongent le trajet jusqu'au
   * robot, mis à jour image par image sans redessiner tout le trajet.
   */
  passed: Array<[number, number]> = [];
  private _anim?: Animation;
  private _interval = 2500;
  private _lastPoseAt = 0;
  private _raf = 0;

  /**
   * @param _frame image intermédiaire : placer le robot sans redessiner tout le composant
   * @param _redraw rendu complet : animation terminée (trajet entier)
   */
  constructor(
    private readonly _frame: () => void,
    private readonly _redraw: () => void,
  ) {}

  get animating(): boolean {
    return !!this._anim;
  }

  /** Retour dans la page pendant une animation (rAF annulé au départ) : robot posé, trajet complet. */
  resume(): void {
    if (!this._anim) return;
    this._settle({ ...this._anim.to });
  }

  stop(): void {
    cancelAnimationFrame(this._raf);
  }

  /**
   * Nouvelle carte reçue.
   * @param prev carte précédente du même étage (absente : robot posé, pas animé)
   */
  update(model: MapModel, prev?: MapModel): void {
    const to = model.robot;
    const now = performance.now();
    if (!to || !this.pose || !prev) {
      this._settle(to ?? undefined);
      return;
    }
    // Angles comparés à 360° près : l'angle affiché est déroulé (190° pour un cap de -170°).
    const same = (p?: Pose) => !!p && to.x === p.x && to.y === p.y && Math.abs(turn(to.angle, p.angle)) < 1e-6;
    if (same(this._anim?.to) || same(this.pose)) return;
    const gap = now - this._lastPoseAt;
    if (this._lastPoseAt && gap < 10000) this._interval = this._interval * 0.6 + gap * 0.4;
    this._lastPoseAt = now;
    if (Math.hypot(to.x - this.pose.x, to.y - this.pose.y) > JUMP_MM) {
      this._settle(to);
      return;
    }
    const base = pathCount(prev);
    // Trajet dessiné : jusqu'au dernier point atteint (animation interrompue : ceux déjà passés compris).
    const shownNow = Math.min(base, this._anim ? this._reachedShown(this._anim) : Infinity);
    const route: Waypoint[] = [{ x: this.pose.x, y: this.pose.y, shown: shownNow, onPath: false, angle: this.pose.angle }];
    // Animation précédente interrompue : ses points pas encore atteints restent à parcourir.
    if (this._anim) route.push(...this._remaining(this._anim));
    route.push(...this._newPoints(model, base, this.pose, to));
    route.push({ x: to.x, y: to.y, shown: Math.max(base, ...route.map((p) => p.shown)), onPath: false, angle: to.angle });
    const cum = [0];
    for (let i = 1; i < route.length; i++) cum.push(cum[i - 1] + Math.hypot(route[i].x - route[i - 1].x, route[i].y - route[i - 1].y));
    const follows = this._orient(route, cum);
    this._anim = {
      route,
      cum,
      to: { x: to.x, y: to.y, angle: route[route.length - 1].angle },
      follows,
      t0: now,
      dur: Math.min(6000, Math.max(800, this._interval)),
    };
    this.pathShown = shownNow;
    this.passed = [];
    cancelAnimationFrame(this._raf);
    this._raf = requestAnimationFrame(() => this._tick());
  }

  /** Robot posé sans animation, trajet complet. */
  private _settle(pose: Pose | undefined): void {
    this.pose = pose;
    this._anim = undefined;
    this.pathShown = Infinity;
    this.passed = [];
  }

  /**
   * Orientation à chaque point du chemin, déroulée (pas de tour complet) : sens du tronçon qui
   * en part, si l'angle annoncé par le robot correspond au sens de son dernier tronçon (même
   * convention) ; sinon rotation régulière de l'angle de départ à l'angle d'arrivée.
   */
  private _orient(route: Waypoint[], cum: number[]): boolean {
    const last = route.length - 1;
    const total = cum[last];
    const start = route[0].angle;
    const end = start + turn(start, route[last].angle);
    const before = route.slice(0, last).reverse().find((p) => Math.hypot(route[last].x - p.x, route[last].y - p.y) >= MIN_HEADING_MM);
    const follows = !!before && Math.abs(turn(heading(before, route[last]), route[last].angle)) <= HEADING_TOLERANCE;
    let angle = start;
    for (let i = 1; i < last; i++) {
      const target = follows && cum[i + 1] - cum[i] >= 1 ? heading(route[i], route[i + 1]) : null;
      angle = target === null ? (follows ? angle : start + ((end - start) * cum[i]) / Math.max(total, 1)) : angle + turn(angle, target);
      route[i].angle = angle;
    }
    route[last].angle = follows ? angle + turn(angle, route[last].angle) : end;
    return follows;
  }

  /**
   * Points ajoutés au trajet depuis la carte précédente (le chemin réel du robot entre ses deux
   * positions), sauf s'ils sont trop nombreux ou loin du robot (trajet remplacé) : ligne droite.
   */
  private _newPoints(model: MapModel, base: number, from: Pose, to: Pose): Waypoint[] {
    if (pathCount(model) < base) return [];
    const points = pathPointsFrom(model, base);
    const near = (x: number, y: number) => Math.hypot(x - from.x, y - from.y) <= JUMP_MM && Math.hypot(x - to.x, y - to.y) <= JUMP_MM;
    if (points.length > MAX_NEW_POINTS || !points.every(([x, y]) => near(x, y))) return [];
    return points.map(([x, y], i) => ({ x, y, shown: base + i + 1, onPath: true, angle: 0 }));
  }

  /** Nombre de points du trajet atteints sur le chemin en cours. */
  private _reachedShown(anim: Animation): number {
    const d = this._distance(anim);
    return Math.max(anim.route[0].shown, ...anim.route.filter((_, i) => anim.cum[i] <= d).map((p) => p.shown));
  }

  /** Points du chemin en cours pas encore atteints (cible comprise). */
  private _remaining(anim: Animation): Waypoint[] {
    const d = this._distance(anim);
    return anim.route.filter((_, i) => i > 0 && anim.cum[i] > d);
  }

  /** Distance parcourue sur le chemin, à vitesse régulière sur la durée. */
  private _distance(anim: Animation): number {
    const k = Math.min(1, (performance.now() - anim.t0) / anim.dur);
    return k * anim.cum[anim.cum.length - 1];
  }

  private _tick(): void {
    const anim = this._anim;
    if (!anim) return;
    const k = Math.min(1, (performance.now() - anim.t0) / anim.dur);
    if (k >= 1) {
      this._settle({ ...anim.to });
      this._redraw();
      return;
    }
    const d = k * anim.cum[anim.cum.length - 1];
    // Tronçon en cours : dernier point atteint, et le suivant.
    let j = 0;
    while (j + 1 < anim.route.length - 1 && anim.cum[j + 1] <= d) j++;
    const a = anim.route[j];
    const b = anim.route[j + 1];
    const len = anim.cum[j + 1] - anim.cum[j];
    const along = d - anim.cum[j];
    const f = len > 0 ? Math.min(1, along / len) : 1;
    // Le robot garde le sens du tronçon, et tourne vers le suivant sur sa fin.
    const g = !anim.follows ? f : len > 0 ? Math.min(1, Math.max(0, (along - Math.max(0, len - TURN_MM)) / Math.min(TURN_MM, len))) : 1;
    this.pose = { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, angle: a.angle + (b.angle - a.angle) * g };
    // Points du trajet atteints (ceux du départ exclus : déjà dessinés).
    this.passed = anim.route
      .slice(1, j + 1)
      .filter((p) => p.onPath && p.shown > this.pathShown)
      .map((p) => [p.x, p.y]);
    this._frame();
    this._raf = requestAnimationFrame(() => this._tick());
  }
}
