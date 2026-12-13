// Progression du nettoyage en cours : pièces terminées, pièce en cours, surface restante.
//
// Les pièces terminées viennent du robot quand il les signale (completed_segments).
// Sinon, une pièce est considérée terminée quand le robot la quitte après y être
// resté assez longtemps (simple passage pour aller ailleurs : pas compté).
//
// Plusieurs passages : le robot annonce la surface DISTINCTE nettoyée et fait ses passages pièce
// par pièce ; pendant les passages supplémentaires d'une pièce, la surface ne bouge plus. Ce temps
// figé (suivi par l'intégration) est converti en travail fait, à la vitesse mesurée au premier
// passage : un passage supplémentaire dure environ 0,6 fois le premier (réglé sur deux nettoyages
// réels, D10 Plus : 0,5 à 1 selon la pièce). Le pourcentage ne recule jamais pendant un nettoyage.

import type { TaskInfo } from "../api";
import type { HassEntity } from "../ha-types";
import type { MapModel } from "../map/model";

/** Temps minimal passé dans une pièce pour la compter terminée en la quittant (ms). */
const MIN_STAY_MS = 60_000;
/** Écart normal entre deux hausses de surface au premier passage (min) : au-delà, temps figé. */
const GRACE_MIN = 2;
/** Passages inconnus : surface figée depuis ce temps (min), passage supplémentaire en cours. */
const EXTRA_STALL_MIN = 5;
/** Une pièce : premier passage fini quand la surface en couvre au moins cette part et se fige. */
const FIRST_PASS_COVERED = 0.6;
/** Durée d'un passage supplémentaire, par rapport au premier. */
const LATER_PASS_FACTOR = 0.6;
/** Plusieurs passages estimés au temps : jamais 100 % avant la fin réelle. */
const ESTIMATE_MAX = 0.99;

export type RoomState = "done" | "current" | "todo";

export interface RoomProgress {
  id: number;
  name: string;
  area: number;
  state: RoomState;
}

export interface CleaningProgress {
  /** Pièces du nettoyage (vide pour un nettoyage de zone ou de point). */
  rooms: RoomProgress[];
  /** Surface prévue (m², 0 si inconnue) et surface déjà nettoyée. */
  total: number;
  cleaned: number;
  /** 0 → 1, ou undefined si la surface prévue est inconnue. */
  ratio?: number;
  /** Plusieurs passages demandés depuis Home Assistant : nombre, et passage en cours (une seule pièce). */
  passes?: number;
  pass?: number;
  /** Passages inconnus (lancé depuis l'appli…) et surface couverte : passage supplémentaire en cours. */
  extraPass?: boolean;
}

/** Une tâche est en cours (y compris en pause ou en erreur au milieu). */
const inTask = (vac?: HassEntity) => !!vac && ["cleaning", "paused", "error"].includes(vac.state);

export class ProgressTracker {
  private _done = new Set<number>();
  private _current?: number;
  private _since = 0;
  /** Plus haut pourcentage du nettoyage en cours (estimation au temps : jamais de recul). */
  private _best = 0;
  private _minutes = -1;

  /** À appeler à chaque nouvelle carte ou changement d'état ; `undefined` hors nettoyage. */
  update(model: MapModel | undefined, vac: HassEntity | undefined, task?: TaskInfo | null): CleaningProgress | undefined {
    if (!inTask(vac) || !model || model.empty) {
      this._done.clear();
      this._current = undefined;
      this._best = 0;
      this._minutes = -1;
      return undefined;
    }
    // Zone, nettoyage localisé ou « aller ici » : pas de liste de pièces ni de ratio sur toute la maison.
    const zoneTask = model.activeAreas.length > 0 || model.activePoints.length > 0;
    const visible = model.rooms.filter((r) => !r.hidden);
    const planned = zoneTask ? [] : model.activeSegments.length ? visible.filter((r) => model.activeSegments.includes(r.id)) : visible;

    // Pièce où se trouve le robot.
    let current: number | undefined;
    if (model.robot) {
      const [sx, sy] = model.toScreen(model.robot.x, model.robot.y);
      current = model.roomAt(sx, sy) || undefined;
    }
    const now = Date.now();
    if (current !== this._current) {
      if (this._current !== undefined && now - this._since >= MIN_STAY_MS) this._done.add(this._current);
      this._current = current;
      this._since = now;
    }
    for (const id of model.completedSegments) this._done.add(id);

    const rooms = planned.map((r): RoomProgress => ({
      id: r.id,
      name: r.name,
      area: r.area,
      state: r.id === current ? "current" : this._done.has(r.id) ? "done" : "todo",
    }));
    const total = zoneTask ? 0 : Math.round(planned.reduce((s, r) => s + r.area, 0));
    const cleaned = Number(vac!.attributes.cleaned_area ?? 0);
    const minutes = Number(vac!.attributes.cleaning_time);
    // Nouveau nettoyage sans retour à la base (temps reparti de zéro) : pourcentage repris de zéro.
    if (Number.isFinite(minutes)) {
      if (minutes < this._minutes) this._best = 0;
      this._minutes = minutes;
    }
    const progress: CleaningProgress = { rooms, total, cleaned, ratio: total > 0 ? Math.min(1, cleaned / total) : undefined };
    const result = progress.ratio === undefined ? progress : withPasses(progress, minutes, task);
    if (result.ratio === undefined) return result;
    this._best = Math.max(this._best, result.ratio);
    return { ...result, ratio: this._best };
  }
}

/**
 * Progression avec plusieurs passages : premier passage à la surface, passages suivants au temps
 * passé sans hausse de surface. Passages inconnus : « passage supplémentaire » quand la surface ne
 * bouge plus depuis un moment alors que le robot continue.
 */
export function withPasses(p: CleaningProgress, minutes: number, task?: TaskInfo | null): CleaningProgress {
  if (!task || !Number.isFinite(minutes) || p.total <= 0) return p;
  // Suivi d'un nettoyage précédent (carte pas encore renvoyée après un nouveau départ) : ignoré.
  if ((task.area_at !== null && minutes < task.area_at) || (task.stall ?? 0) > minutes) return p;
  const sinceArea = task.area_at === null ? 0 : minutes - task.area_at;
  const open = sinceArea > GRACE_MIN ? sinceArea - 1 : 0;
  const stall = (task.stall ?? 0) + open;
  const repeats = task.repeats;
  if (repeats !== null && repeats > 1) {
    const first = Math.min(1, p.cleaned / p.total);
    const rate = p.cleaned / Math.max(1, minutes - stall);
    const extra = Math.min(repeats - 1, (stall * rate) / (LATER_PASS_FACTOR * p.total));
    const pass = p.rooms.length !== 1 ? undefined : first >= FIRST_PASS_COVERED && stall > 0 ? Math.min(repeats, 2 + Math.floor(extra)) : 1;
    return { ...p, ratio: Math.min(ESTIMATE_MAX, (first + extra) / repeats), passes: repeats, pass };
  }
  if (repeats === null && open >= EXTRA_STALL_MIN) return { ...p, extraPass: true };
  return p;
}
