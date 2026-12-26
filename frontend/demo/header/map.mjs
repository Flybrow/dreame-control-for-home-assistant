// Carte de l'en-tête : le logement de la démo, avec un trajet dense aux coins arrondis et peu
// d'annotations (lisible en petit). Points en cases de la carte (50 mm), y vers le haut.

import { fakeMap, roomNamesIn } from "../fake-map.ts";

/** Position sur la carte du robot (mm) d'un point en cases. */
export const mm = ([cx, cy]) => [-5000 + cx * 50, -3250 + cy * 50];

/** Départ d'un segment et points proches de ses bouts : le lissage de l'interface n'arrondit que les coins. */
const edge = (a, b, radius = 4) => {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (length <= 2 * radius) return [a];
  const at = (d) => [a[0] + ((b[0] - a[0]) * d) / length, a[1] + ((b[1] - a[1]) * d) / length];
  return [a, at(radius), at(length - radius)];
};
export const dense = (corners) => [...corners.slice(0, -1).flatMap((p, i) => edge(p, corners[i + 1])), corners.at(-1)];

/**
 * Allers-retours verticaux de x0 à x1, entre y0 et top(x) : en haut, le robot change de colonne à la
 * hauteur permise par les deux (il contourne une zone interdite).
 */
export const zigzag = (x0, x1, y0, y1, step, top = () => y1) => {
  const out = [];
  let up = true;
  for (let x = x0; step > 0 ? x <= x1 : x >= x1; x += step, up = !up) {
    if (up) {
      out.push([x, y0], [x, top(x)]);
      const next = x + step;
      if (top(next) < top(x) && (step > 0 ? next <= x1 : next >= x1)) out.push([x, top(next)]);
    } else {
      if (top(x) > top(x - step)) out.push([x, top(x - step)]);
      out.push([x, top(x)], [x, y0]);
    }
  }
  return out;
};

/** Zone interdite déjà présente (bureau) : coins [x0, y0, x1, y1]. */
export const OFFICE_ZONE = [46, 106, 64, 121];

/** Début du nettoyage : départ de la base, puis tour du salon. */
export const LIVE_START = [
  [118, 9], [118, 21], [100, 24], [88, 24],
  [88, 8], [8, 8], [8, 66], [88, 66], [88, 30], [84, 26], [84, 12], [12, 12],
];

/** Nettoyage passé (Historique) : toutes les pièces, en évitant la zone ajoutée dans le salon. */
export const pastPaths = (zone) =>
  [
    [[118, 9], [118, 21], [92, 24], ...zigzag(88, 8, 8, 66, -4, (x) => (x > zone[0] - 4 ? zone[1] - 5 : 66))],
    [[27, 70], [27, 76], ...zigzag(8, 40, 76, 122, 4), ...zigzag(44, 66, 76, 101, 4)],
    [[98, 25], ...zigzag(98, 136, 8, 34, 4)],
    [[106, 36], [106, 43], ...zigzag(98, 136, 44, 66, 4)],
    [[142, 21], ...zigzag(146, 192, 8, 56, 4)],
    [[156, 60], [156, 66], ...zigzag(146, 192, 66, 96, 4)],
  ].map(dense);

/** Réponse de la démo (?map=…) : `paths` en cases, `robot` : [x, y, cap]. */
export const headerMap = (lang, { paths, robot, zones = [OFFICE_ZONE] }) => ({
  names: roomNamesIn(lang),
  map: {
    ...fakeMap(false, 0, true),
    robot_position: [...mm(robot), robot[2]].map(Math.round),
    path: paths.map((path) => [1, ...path.flatMap((p) => mm(p).map(Math.round))]),
    no_go: zones.map(([x0, y0, x1, y1]) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].flatMap(mm)),
    no_mop: [],
    virtual_walls: [],
    furnitures: [],
    curtains: [],
  },
});
