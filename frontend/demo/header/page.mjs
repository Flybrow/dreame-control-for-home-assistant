// Page de la démo préparée pour l'en-tête : carte de map.mjs, police de Home Assistant, date fixe, et de
// quoi chercher dans l'interface à travers les « shadow roots ».

import { useRoboto } from "../fonts.mjs";
import { checkShown, freezeDate, rendered, watchErrors } from "../harness.mjs";

/** Fenêtre de l'en-tête, et densité des captures : réduites de moitié à la largeur d'un README sur GitHub. */
export const VIEW = { width: 920, height: 600, deviceScaleFactor: 1.2 };
const NOW = "2026-12-26T10:42:00+01:00";

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** Dans la page : recherche dans toute l'interface, rectangle d'un élément, style ajouté à un composant. */
function installTools() {
  window.deepAll = (selector, root = document) => {
    const out = [...root.querySelectorAll(selector)];
    for (const el of root.querySelectorAll("*")) if (el.shadowRoot) out.push(...window.deepAll(selector, el.shadowRoot));
    return out;
  };
  window.deep = (selector) => window.deepAll(selector)[0];
  window.box = (el) => {
    const r = el.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height };
  };
  window.styleIn = (host, css) => {
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(css);
    host.shadowRoot.adoptedStyleSheets = [...host.shadowRoot.adoptedStyleSheets, sheet];
  };
}

/** Dans la page : état du robot, et carte du nettoyage passé, donnés à l'interface. */
function setHome(robot, past) {
  const panel = document.querySelector("dreame-control-panel");
  const { hass } = panel;
  const vacuum = hass.states["vacuum.robot"];
  panel.hass = {
    ...hass,
    states: { ...hass.states, "vacuum.robot": { ...vacuum, attributes: { ...vacuum.attributes, ...robot } } },
    callWS: async (message) => (message.type === "dreame_control/map/history" ? past : hass.callWS(message)),
  };
}

/**
 * Onglet de la démo ouvert et dessiné. `map` : carte (headerMap), `robot` : attributs du robot, `past` :
 * carte d'un nettoyage passé, `tilt` : vue 3D. Renvoie la page et close(), qui la contrôle une dernière fois,
 * la ferme et donne ses erreurs.
 */
export async function openDemo(browser, server, { lang, tab, map, robot, past, tilt = false }) {
  // Contexte isolé : la mémoire du navigateur (vue 3D) n'est pas partagée entre les captures.
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  await page.setViewport(VIEW);
  const errors = watchErrors(page);
  await page.emulateTimezone("Europe/Paris");
  await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  await page.evaluateOnNewDocument(freezeDate, Date.parse(NOW));
  await page.evaluateOnNewDocument((on) => localStorage.setItem("dreame_control.tilt.demo", on ? "1" : "0"), tilt);
  await page.evaluateOnNewDocument(installTools);
  await page.setRequestInterception(true);
  page.on("request", (request) => {
    if (request.url().endsWith("/header-map.json")) request.respond({ contentType: "application/json", body: JSON.stringify(map) });
    else request.continue();
  });
  await page.goto(`http://localhost:${server.port}/index.html?static=1&dark=1&lang=${lang}&tab=${tab}&map=header-map.json`, { waitUntil: "networkidle0" });
  await useRoboto(page);
  await page.evaluate(setHome, robot, past);
  await page.waitForFunction(rendered, { timeout: 15_000, polling: 100 });
  await page.evaluate(() => document.fonts.ready);
  // Onglet demandé par la démo (appliqué après un court délai).
  await sleep(1500);
  const check = async () => errors.push(...(await page.evaluate(checkShown, tab)));
  await check();
  const close = async () => {
    await check();
    await context.close();
    return [...new Set(errors)];
  };
  return { page, close };
}
