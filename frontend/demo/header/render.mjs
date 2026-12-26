// Image fixe de l'en-tête à un instant donné, sans curseur ni texte défilant (comme avec « moins
// d'animations ») : aperçu du dépôt sur les réseaux (assets/social-preview.png).
//
//   node demo/header/render.mjs <entrée.svg> <sortie.png> <seconde>

import { readFile } from "node:fs/promises";
import { launchBrowser } from "../browser.mjs";

const [input, output, second] = process.argv.slice(2);
const svg = await readFile(input, "utf8");
const [width, height] = svg.match(/width="(\d+)" height="(\d+)"/).slice(1).map(Number);
const browser = await launchBrowser();
const page = await browser.newPage();
await page.setViewport({ width, height });
await page.setContent(`<style>body{margin:0}svg{display:block}.live{display:none}svg .still{display:inline}</style>${svg}`);
await page.evaluate(async (time) => {
  for (const animation of document.getAnimations()) {
    animation.pause();
    animation.currentTime = time;
  }
  await Promise.all([...document.querySelectorAll("image")].map((image) => image.decode()));
}, Number(second) * 1000);
await page.screenshot({ path: output });
await browser.close();
