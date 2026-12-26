// Outils communs aux captures du mode démo (images du README : shots.mjs, et son en-tête animé :
// header/ ; comparaison visuelle du CI : visual.mjs) : serveur local, date fixe, attente du dessin,
// contrôles de la page.

import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, resolve, sep } from "node:path";
import { once } from "node:events";
import { fileURLToPath } from "node:url";

const DEMO = fileURLToPath(new URL(".", import.meta.url));
const BUNDLE_DIR = resolve(DEMO, "../../custom_components/dreame_control/control/www");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".png": "image/png", ".json": "application/json", ".svg": "image/svg+xml" };

/** Moment montré dans les images du README (en-tête et captures). */
const README_DATE = "2026-12-26T10:42:00+01:00";

/** Dans la page, avant tout script : date fixe (le temps continue de s'écouler depuis ce point) : textes « dans 2 h »… stables. */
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

/**
 * Page à préparer avant de l'ouvrir pour que la même interface donne les mêmes images : date et fuseau fixes,
 * « moins d'animations » (l'interface coupe alors les siennes), vue 3D ou non. Renvoie la liste de ses erreurs,
 * remplie au fur et à mesure.
 */
export async function preparePage(page, { date = README_DATE, tilt = false } = {}) {
  const errors = watchErrors(page);
  await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await page.emulateTimezone("Europe/Paris");
  await page.evaluateOnNewDocument(freezeDate, Date.parse(date));
  await page.evaluateOnNewDocument((on) => localStorage.setItem("dreame_control.tilt.demo", on ? "1" : "0"), tilt);
  return errors;
}

// Les deux fonctions suivantes s'exécutent dans la page : deep() y est défini par la démo (demo.ts).

/** Vrai quand la carte est peinte (canvas non vide), la tuile affichée, ou un onglet sans carte
 *  (Réglages, Entretien) affiché. */
export function rendered(tile) {
  if (tile) return !!deep("ha-card .head");
  const canvas = deep("canvas.base");
  if (canvas) return canvas.width > 1;
  return !!deep(".content.no-map");
}

/** Après la mise en situation : liste des écarts avec ce qui est demandé (onglet actif, aucun
 *  message d'erreur, carte réellement peinte et pas d'une seule couleur). */
export function checkShown(tab, tile) {
  const issues = [];
  if (tab) {
    const selected = deep(`[role="tablist"] [role="tab"]:nth-child(${tab + 1})`);
    if (selected?.getAttribute("aria-selected") !== "true") issues.push(`onglet ${tab} non affiché`);
  }
  // Message d'erreur affiché dans la page (réponse que la démo ne donne pas, panne d'un onglet ou du graphique).
  const error = deep('.message.error, [role="alert"]');
  if (error) issues.push(`erreur affichée : ${error.textContent.trim()}`);
  if (tile || deep(".content.no-map")) return issues;
  const canvas = deep("canvas.base");
  if (!canvas) return [...issues, "carte absente"];
  const { width, height } = canvas;
  const data = canvas.getContext("2d").getImageData(0, 0, width, height).data;
  const colors = new Set();
  // Échantillon sur une grille : une carte peinte a plusieurs couleurs (pièces, murs, fond).
  for (let y = 0; y < height && colors.size < 4; y += Math.max(1, Math.floor(height / 40))) {
    for (let x = 0; x < width && colors.size < 4; x += Math.max(1, Math.floor(width / 40))) {
      const i = (y * width + x) * 4;
      colors.add(`${data[i]},${data[i + 1]},${data[i + 2]},${data[i + 3]}`);
    }
  }
  if (colors.size < 3) issues.push("carte vide (canvas d'une seule couleur)");
  return issues;
}

/** Chemin servi, ou undefined s'il sortirait du dossier autorisé (« ..%2f »). */
const inside = (root, relative) => {
  const path = resolve(root, "." + sep + relative);
  return path === root || path.startsWith(root + sep) ? path : undefined;
};

/** Démo et bundle servis en local (écoute sur 127.0.0.1 seulement) ; renvoie le port. */
export async function startServer() {
  const server = createServer(async (req, res) => {
    let url;
    try {
      url = decodeURIComponent(new URL(req.url, "http://x").pathname);
    } catch {
      res.writeHead(400).end();
      return;
    }
    // Images envoyées à HA (image de fond) : la démo sert toujours son plan fictif. Bundle de
    // l'intégration : servi comme par Home Assistant (vérification de mise à jour).
    const path = url.startsWith("/api/image/serve/")
      ? resolve(DEMO, "plan.svg")
      : url.startsWith("/dreame_control_static/")
        ? inside(resolve(BUNDLE_DIR), url.slice("/dreame_control_static/".length))
        : inside(resolve(DEMO), url.replace(/^\/$/, "/index.html"));
    if (!path) {
      res.writeHead(403).end();
      return;
    }
    let body;
    try {
      body = await readFile(path);
    } catch {
      res.writeHead(404).end();
      return;
    }
    res.writeHead(200, { "content-type": TYPES[extname(path)] ?? "application/octet-stream" });
    res.end(body);
  }).listen(0, "127.0.0.1");
  // Port connu une fois l'écoute prête.
  await once(server, "listening");
  return { port: server.address().port, close: () => server.close() };
}

/**
 * Erreurs de la page : exceptions, console.error, requêtes en échec, réponses HTTP en
 * erreur. Une capture avec une erreur est invalide.
 */
function watchErrors(page) {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  // Les échecs de chargement y sont déjà traités, avec leur adresse, par les contrôles réseau.
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) errors.push(`console : ${m.text()}`);
  });
  page.on("requestfailed", (r) => {
    // Vérification de mise à jour (en-têtes seuls) : sans importance si la page est quittée avant la réponse.
    if (r.failure()?.errorText === "net::ERR_ABORTED" && r.url().includes("/dreame_control_static/")) return;
    errors.push(`requête en échec : ${r.url()} (${r.failure()?.errorText})`);
  });
  page.on("response", (r) => r.status() >= 400 && !r.url().endsWith("/favicon.ico") && errors.push(`HTTP ${r.status()} : ${r.url()}`));
  return errors;
}

