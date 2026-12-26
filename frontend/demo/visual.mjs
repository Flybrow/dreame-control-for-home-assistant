// Comparaison visuelle (CI) : captures du mode démo comparées à des images de référence.
//
//   node demo/visual.mjs            compare ; échoue au-delà d'un petit écart (visual-compare.mjs)
//   node demo/visual.mjs --update   réécrit les images de référence
//
// Les références sont produites sur le CI (Linux, polices et Chrome du CI) : des captures
// faites sous Windows ou macOS diffèrent toujours un peu (polices). En cas d'écart voulu,
// scripts/visual_baseline.sh reprend les captures du CI comme références. Chrome est celui
// de Puppeteer, à version fixe (BROWSER=<chemin> pour en utiliser un autre). Résultats
// (capture, différence) : frontend/visual/out/.

import { mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Browser, computeExecutablePath, install } from "@puppeteer/browsers";
import puppeteer, { PUPPETEER_REVISIONS } from "puppeteer-core";
import { checkShown, rendered, startServer, watchErrors } from "./harness.mjs";
import { compare } from "./visual-compare.mjs";

const ROOT = fileURLToPath(new URL("..", import.meta.url));
const BASELINE = join(ROOT, "visual", "baseline");
const OUT = join(ROOT, "visual", "out");
const UPDATE = process.argv.includes("--update");

/**
 * Scènes : nom, paramètres de la démo, largeur, hauteur, options. Toutes en mode statique
 * (aucune mise à jour de la carte), « moins d'animations » demandé (l'interface coupe alors
 * toutes ses animations), date et fuseau fixes.
 */
const SCENES = [
  ["panel-clean-dark", "dark=1&rooms=2,4", 1280, 760],
  ["panel-editor-dark", "dark=1&tab=1&tool=1", 1280, 760],
  ["panel-planning-light", "dark=0&tab=2", 1280, 760, { click: ["dc-schedules-section >>> button.fold", "dc-robot-schedules >>> button.fold"] }],
  ["panel-settings-dark", "dark=1&tab=3", 1280, 760],
  ["panel-maintenance-light", "dark=0&tab=4", 1280, 760],
  ["panel-history-dark", "dark=1&tab=5", 1280, 760],
  ["panel-3d-dark", "dark=1&rooms=2,4", 1280, 760, { tilt: true }],
  ["panel-clean-en", "dark=0&lang=en", 1280, 760],
  ["phone-light", "dark=0&narrow=1", 390, 844],
  ["card-light", "dark=0&card=1", 560, 700],
  ["card-menu-dark", "dark=1&card=1", 560, 700, { click: ".tools .menu" }],
  ["card-loading-light", "dark=0&card=1&loading=1", 560, 700, { loading: true }],
  ["tile-light", "dark=0&tile=1", 420, 140, { tile: true }],
];

/** Date fixe (le temps continue de s'écouler depuis ce point) : textes « dans 2 h »… stables. */
function freezeDate(fixed) {
  const Real = Date;
  const offset = fixed - Real.now();
  class FixedDate extends Real {
    constructor(...args) {
      super(...(args.length ? args : [Real.now() + offset]));
    }
    static now() {
      return Real.now() + offset;
    }
  }
  globalThis.Date = FixedDate;
}

async function browserPath() {
  if (process.env.BROWSER) return process.env.BROWSER;
  const cacheDir = join(ROOT, ".cache", "browsers");
  const buildId = PUPPETEER_REVISIONS["chrome-headless-shell"];
  const options = { browser: Browser.CHROMEHEADLESSSHELL, buildId, cacheDir };
  if (!existsSync(computeExecutablePath(options))) await install(options);
  return computeExecutablePath(options);
}

await rm(OUT, { recursive: true, force: true });
await mkdir(OUT, { recursive: true });
await mkdir(BASELINE, { recursive: true });
const server = await startServer();
// CI (Ubuntu 24.04) : AppArmor interdit le bac à sable de ce Chrome téléchargé ; la page
// servie est locale et de confiance.
const args = ["--font-render-hinting=none", ...(process.env.CI ? ["--no-sandbox"] : [])];
const browser = await puppeteer.launch({ executablePath: await browserPath(), headless: true, args });
const failures = [];
for (const [name, query, width, height, opts = {}] of SCENES) {
  const page = await browser.newPage();
  await page.setViewport({ width, height, deviceScaleFactor: 1 });
  await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await page.emulateTimezone("Europe/Paris");
  const errors = watchErrors(page);
  await page.evaluateOnNewDocument(freezeDate, Date.parse("2026-12-07T10:00:00+01:00"));
  await page.evaluateOnNewDocument((t) => localStorage.setItem("dreame_control.tilt.demo", t ? "1" : "0"), !!opts.tilt);
  // Français par défaut ; une scène peut demander une autre langue (la démo lit la première).
  const lang = query.includes("lang=") ? "" : "lang=fr&";
  await page.goto(`http://localhost:${server.port}/index.html?static=1&${lang}${query}`, { waitUntil: "networkidle0" });
  if (!opts.loading) {
    try {
      await page.waitForFunction(rendered, { timeout: 15_000, polling: 200 }, !!opts.tile);
    } catch {
      errors.push("interface non dessinée après 15 s");
    }
  }
  // Onglet, outil et sélection demandés par la démo (appliqués après un court délai).
  await new Promise((r) => setTimeout(r, 1500));
  if (!opts.loading) {
    const tab = Number(new URLSearchParams(query).get("tab") ?? 0);
    errors.push(...(await page.evaluate(checkShown, tab, !!opts.tile)));
  }
  for (const selector of opts.click ? [opts.click].flat() : []) {
    await page.click(`>>> ${selector}`);
    await new Promise((r) => setTimeout(r, 500));
  }
  const shot = await page.screenshot();
  await page.close();
  if (errors.length) {
    failures.push(`${name} : ${errors.join(" | ")}`);
    continue;
  }
  const baseline = join(BASELINE, `${name}.png`);
  if (UPDATE) {
    await writeFile(baseline, shot);
    console.log(`${name} : référence écrite`);
    continue;
  }
  await writeFile(join(OUT, `${name}.png`), shot);
  if (!existsSync(baseline)) {
    failures.push(`${name} : pas d'image de référence (scripts/visual_baseline.sh)`);
    continue;
  }
  const result = compare(await readFile(baseline), shot);
  if (result.diff) await writeFile(join(OUT, `${name}.diff.png`), result.diff);
  const line = `${name} : ${result.text}`;
  if (result.ok) console.log(line);
  else failures.push(line);
}
await browser.close();
server.close();
if (failures.length) {
  console.error(`\nÉcarts visuels ou erreurs :\n${failures.map((f) => `  ${f}`).join("\n")}`);
  console.error(`Captures et différences : ${resolve(OUT)}`);
  process.exit(1);
}
console.log(UPDATE ? "\nRéférences à jour." : "\nAucun écart visuel.");
