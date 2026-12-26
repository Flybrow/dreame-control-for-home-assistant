// Comparaison de deux captures (visual.mjs) : assez semblables, ou non.

import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";

/** Écart toléré : pixels différents (anticrénelage exclu), au plus 0,1 % de l'image. */
export const MAX_RATIO = 0.001;
export const MIN_PIXELS = 100;
/** Et au même endroit (carré de 40 px) : 0,1 % de l'image suffirait à un bouton entier. */
export const SQUARE = 40;
export const MAX_IN_SQUARE = 60;

/** Le plus grand nombre de pixels différents dans un même carré (carrés décalés d'un demi-côté). */
function densest(diff, width, height) {
  const step = SQUARE / 2;
  const columns = Math.ceil(width / step);
  const rows = Math.ceil(height / step);
  const cells = new Uint32Array(columns * rows);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * 4;
      // Rouge pur : pixel différent (le reste est gris, ou jaune pour l'anticrénelage).
      if (diff[i] === 255 && diff[i + 1] === 0 && diff[i + 2] === 0) cells[Math.floor(y / step) * columns + Math.floor(x / step)]++;
    }
  }
  const cell = (column, row) => (column < columns && row < rows ? cells[row * columns + column] : 0);
  let max = 0;
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      max = Math.max(max, cell(column, row) + cell(column + 1, row) + cell(column, row + 1) + cell(column + 1, row + 1));
    }
  }
  return max;
}

/** Compare deux PNG : `ok`, phrase à afficher, et image des différences (sauf tailles différentes). */
export function compare(expected, actual) {
  const a = PNG.sync.read(expected);
  const b = PNG.sync.read(actual);
  if (a.width !== b.width || a.height !== b.height) return { ok: false, text: "taille différente" };
  const diff = new PNG({ width: a.width, height: a.height });
  const pixels = pixelmatch(a.data, b.data, diff.data, a.width, a.height, { threshold: 0.1, includeAA: false });
  const allowed = Math.max(MIN_PIXELS, a.width * a.height * MAX_RATIO);
  const local = densest(diff.data, a.width, a.height);
  return {
    ok: pixels <= allowed && local <= MAX_IN_SQUARE,
    text: `${pixels} pixels différents (toléré : ${Math.round(allowed)}), ${local} au même endroit (toléré : ${MAX_IN_SQUARE})`,
    diff: PNG.sync.write(diff),
  };
}
