// Déroulé de l'en-tête : instants des écrans et des gestes, et position du robot à chaque instant.
// Toutes les animations de scripts/readme_header/ suivent cette boucle (sauf l'anneau et la pastille du robot,
// qui tournent sans fin).

import { dense, LIVE_START, zigzag } from "./map.mjs";

/** Instants en secondes. */
export const TIMES = {
  total: 29.6,
  /** Durée d'un défilement d'écran, et début de chacun (le dernier ramène au premier). */
  slide: 0.65,
  slides: [7.3, 13.7, 17.4, 21.6, 25.2, 28.95],
  /** Bascule 3D, image par image. */
  tilt: [3.3, 3.65],
  tiltFrames: 5,
  /** Surface, durée et batterie mises à jour. */
  later: 5.2,
  /** Éditeur : zone interdite ajoutée, glissée, enregistrée. */
  add: 9.1,
  drag: [10.3, 11.2],
  save: 12.35,
  /** Programmation activée. */
  toggle: 15.6,
  /** Défilement des pages longues. */
  scrollSettings: [18.6, 20.6],
  scrollCare: [23.0, 24.0],
  /** Nettoyage passé ouvert. */
  open: 26.9,
};

/** Zone interdite dessinée pendant la démonstration (cases) : le robot l'évite ensuite. */
export const NEW_ZONE = [70, 47, 90, 67];
const top = (x) => (x >= NEW_ZONE[0] - 4 ? NEW_ZONE[1] - 5 : 62);

/** Trajet déjà fait au début de la boucle, puis allers-retours parcourus pendant l'en-tête (cases). */
export const START = dense(LIVE_START);
export const ZIGZAG = dense(zigzag(12, 84, 12, 62, 4, top));

// --- Trajet lissé comme dans l'interface : courbes passant par les milieux des segments ----------------

const middle = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
const lerp = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
const distance = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);

/** Morceaux [départ, point de contrôle, arrivée]. */
const pieces = (points) => {
  const out = [];
  let from = points[0];
  for (let i = 1; i < points.length - 1; i++) {
    const to = middle(points[i], points[i + 1]);
    out.push([from, points[i], to]);
    from = to;
  }
  return [...out, [from, middle(from, points.at(-1)), points.at(-1)]];
};
const pointAt = ([a, c, b], u) => lerp(lerp(a, c, u), lerp(c, b, u), u);
/** Morceau droit, parcouru dans un seul sens. */
const isStraight = ([a, c, b]) => {
  const cross = (c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0]);
  const forward = (c[0] - a[0]) * (b[0] - c[0]) + (c[1] - a[1]) * (b[1] - c[1]);
  return Math.abs(cross) < 1e-6 && forward >= 0;
};
const text = (point) => point.map((v) => String(Math.round(v * 10) / 10)).join(" ");
/** Attribut `d` d'un trajet. */
export const pathData = (points) =>
  `M${text(points[0])}` + pieces(points).map((p) => (isStraight(p) ? `L${text(p[2])}` : `Q${text(p[1])} ${text(p[2])}`)).join("");

const FINE = 12;
const CURVE = pieces(ZIGZAG);
/** Repères fins le long du trajet : distance (cases), morceau, position dans le morceau. */
const MARKS = [{ s: 0, i: 0, u: 0 }];
CURVE.forEach((piece, i) => {
  for (let k = 1; k <= FINE; k++) {
    MARKS.push({ s: MARKS.at(-1).s + distance(pointAt(piece, (k - 1) / FINE), pointAt(piece, k / FINE)), i, u: k / FINE });
  }
});
const LENGTH = MARKS.at(-1).s;

// --- Distance parcourue selon l'heure ---------------------------------------------------------------------

/** Déjà parcouru au début de la boucle (cases) : assez pour un tracé visible, le robot loin de l'étiquette du salon. */
const HEAD_START = 138;
/** Pièce finie quand l'écran des programmations s'en va. */
export const RUN_END = TIMES.slides[2] + TIMES.slide;
/** Robot immobile pendant la bascule 3D (images fixes). */
const [PAUSE_FROM, PAUSE_TO] = TIMES.tilt;
const PAUSE = PAUSE_TO - PAUSE_FROM;
const SPEED = (LENGTH - HEAD_START) / (RUN_END - PAUSE);
const distanceAt = (t) => Math.min(LENGTH, HEAD_START + SPEED * (t <= PAUSE_FROM ? t : Math.max(PAUSE_FROM, t - PAUSE)));
const timeAt = (s) => {
  const t = (s - HEAD_START) / SPEED;
  return t <= PAUSE_FROM ? t : t + PAUSE;
};

/** Repère k qui suit la distance s, part r entre k-1 et k, morceau i et position u. */
const locate = (s) => {
  const k = Math.max(1, MARKS.findIndex((m) => m.s >= s - 1e-9));
  const [a, b] = [MARKS[k - 1], MARKS[k]];
  const r = b.s > a.s ? Math.max(0, Math.min(1, (s - a.s) / (b.s - a.s))) : 1;
  return { k, r, i: b.i, u: (a.i === b.i ? a.u : 0) * (1 - r) + b.u * r };
};
/** Cap sur un morceau (degrés, 90 = vers le haut de la carte). */
const headingAt = ([a, c, b], u) => {
  const direction = [0, 1].map((n) => (1 - u) * (c[n] - a[n]) + u * (b[n] - c[n]));
  return (Math.atan2(direction[1], direction[0]) * 180) / Math.PI;
};

/** Position [x, y, cap] (cases) à l'instant t. */
export const poseAt = (t) => {
  const { i, u } = locate(distanceAt(t));
  return [...pointAt(CURVE[i], u), headingAt(CURVE[i], u)];
};
/** Trajet (cases) à l'instant t, position du robot comprise : ce que l'intégration aurait envoyé. */
export const walked = (t) => [...START, ...ZIGZAG.slice(0, locate(distanceAt(t)).i + 1), poseAt(t).slice(0, 2)];

/**
 * Images clés du robot entre deux instants, sur le trajet projeté à l'écran (mêmes points que ZIGZAG) :
 * [instant, x, y, rotation à l'écran, longueur de trajet déjà dessinée].
 */
export const robotKeys = (screen, from, to) => {
  const curve = pieces(screen);
  const drawn = [0];
  for (let k = 1; k < MARKS.length; k++) {
    const { i, u } = MARKS[k];
    drawn.push(drawn[k - 1] + distance(pointAt(curve[i], u - 1 / FINE), pointAt(curve[i], u)));
  }
  const key = (t, s) => {
    const { k, r, i, u } = locate(s);
    return [t, ...pointAt(curve[i], u), -headingAt(CURVE[i], u), drawn[k - 1] + (drawn[k] - drawn[k - 1]) * r];
  };
  const keys = [key(from, distanceAt(from)), key(to, distanceAt(to))];
  CURVE.forEach((piece, i) => {
    // Une image clé en fin de ligne droite, trois dans un virage.
    for (const u of isStraight(piece) ? [1] : [1 / 3, 2 / 3, 1]) {
      const mark = MARKS.find((m) => m.i === i && Math.abs(m.u - u) < 1e-6);
      const t = timeAt(mark.s);
      if (t > from + 0.02 && t < to - 0.02) keys.push(key(t, mark.s));
    }
  });
  for (const t of TIMES.tilt) if (t > from && t < to) keys.push(key(t, distanceAt(t)));
  keys.sort((a, b) => a[0] - b[0]);
  // Lignes droites : images clés intermédiaires inutiles (même cap, points alignés) retirées.
  const kept = keys.filter((key, n) => {
    if (n === 0 || n === keys.length - 1) return true;
    const [before, after] = [keys[n - 1], keys[n + 1]];
    const w = (key[0] - before[0]) / (after[0] - before[0]);
    return [1, 2, 3, 4].some((c) => Math.abs(before[c] + (after[c] - before[c]) * w - key[c]) > 0.15);
  });
  // Rotation continue : toujours par le plus court.
  for (let n = 1; n < kept.length; n++) {
    while (Math.abs(kept[n][3] - kept[n - 1][3]) > 180.01) kept[n][3] -= 360 * Math.sign(kept[n][3] - kept[n - 1][3]);
  }
  return { keys: kept.map((key) => key.map((v) => Math.round(v * 1000) / 1000)), length: Math.round(drawn.at(-1) * 10) / 10 };
};
