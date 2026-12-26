// Comparaison visuelle du CI : ce qu'elle laisse passer, ce qu'elle refuse.

import { PNG } from "pngjs";
import { expect, it } from "vitest";
import { compare } from "../demo/visual-compare.mjs";

/** Petite capture (480 × 320, fond gris : 154 pixels différents tolérés) et ses pixels noirs. */
const shot = (black = [], width = 480, height = 320) => {
  const png = new PNG({ width, height });
  png.data.fill(200);
  for (let i = 3; i < png.data.length; i += 4) png.data[i] = 255;
  for (const [x, y] of black) png.data.fill(0, (y * width + x) * 4, (y * width + x) * 4 + 3);
  return PNG.sync.write(png);
};
const square = (x0, y0, size) => Array.from({ length: size * size }, (_, i) => [x0 + (i % size), y0 + Math.floor(i / size)]);
/** 140 pixels épars : sous le seuil de toute l'image, jamais au même endroit. */
const scattered = Array.from({ length: 140 }, (_, i) => [(i % 15) * 32, Math.floor(i / 15) * 32]);

it("même capture, ou écart épars sous le seuil : acceptée", () => {
  expect(compare(shot(), shot())).toMatchObject({ ok: true, text: expect.stringContaining("0 pixels différents") });
  expect(compare(shot(), shot(scattered)).ok).toBe(true);
});

it.each([
  ["au milieu", 245, 145],
  ["à cheval sur les carrés comparés", 235, 155],
  ["dans le coin", 470, 310],
])("icône disparue %s (100 pixels, moins de 0,1 % de l'image) : refusée", (_where, x, y) => {
  const result = compare(shot(square(x, y, 10)), shot());
  expect(result.ok).toBe(false);
  expect(result.text).toContain("100 au même endroit");
  expect(result.diff.length).toBeGreaterThan(0);
});

it("trop de pixels épars, ou taille différente : refusée", () => {
  expect(compare(shot(), shot([...scattered, ...scattered.map(([x, y]) => [x + 16, y])])).ok).toBe(false);
  expect(compare(shot(), shot([], 480, 321))).toEqual({ ok: false, text: "taille différente" });
});
