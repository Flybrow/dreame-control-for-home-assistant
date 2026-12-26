// Navigateur des captures : Chrome sans fenêtre, à la version fixée par Puppeteer (la même en local et sur
// le CI), téléchargé une fois dans .cache/browsers. BROWSER=<chemin> pour en utiliser un autre.

import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { Browser, computeExecutablePath, install } from "@puppeteer/browsers";
import puppeteer, { PUPPETEER_REVISIONS } from "puppeteer-core";

async function browserPath() {
  if (process.env.BROWSER) return process.env.BROWSER;
  const cacheDir = fileURLToPath(new URL("../.cache/browsers", import.meta.url));
  const buildId = PUPPETEER_REVISIONS["chrome-headless-shell"];
  const options = { browser: Browser.CHROMEHEADLESSSHELL, buildId, cacheDir };
  if (!existsSync(computeExecutablePath(options))) await install(options);
  return computeExecutablePath(options);
}

/** `lang` (« fr » ou « en ») : langue du navigateur ; les champs d'heure la suivent, et non celle de la page. */
export async function launchBrowser({ lang, args = [] } = {}) {
  const options = [...args];
  if (lang) options.push(`--lang=${lang === "fr" ? "fr-FR" : "en-US"}`);
  // CI (Ubuntu 24.04) : AppArmor interdit le bac à sable de ce Chrome téléchargé ; la page servie est
  // locale et de confiance.
  if (process.env.CI) options.push("--no-sandbox");
  return puppeteer.launch({ executablePath: await browserPath(), headless: true, args: options });
}
