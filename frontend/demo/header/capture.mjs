// Captures de l'en-tête animé du README, dans frontend/.cache/header/<langue>/ : images et data.json
// (positions). Lancé par scripts/make_header.py, qui les assemble.
//
//   npm run build && node demo/header/capture.mjs fr en

import { mkdir, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { mdiRobotVacuum } from "@mdi/js";
import { launchBrowser } from "../browser.mjs";
import { font } from "../fonts.mjs";
import { startServer } from "../harness.mjs";
import { openDemo, VIEW } from "./page.mjs";
import { SCENES } from "./scenes.mjs";
import { TIMES } from "./timeline.mjs";

const OUT = fileURLToPath(new URL("../../.cache/header", import.meta.url));
/** Pages ouvertes en même temps. */
const PAGES = 3;

/** Captures d'une langue : `data` réunit les positions relevées par les scènes. */
class Take {
  data = { view: VIEW, times: TIMES, icon: mdiRobotVacuum, shots: {}, buttons: {}, labels: {}, paths: {} };

  constructor(folder) {
    this.folder = folder;
  }

  async shot(page, name, { x, y, w, h }, options = {}) {
    await page.screenshot({ path: join(this.folder, `${name}.png`), clip: { x, y, width: w, height: h }, ...options });
    this.data.shots[name] = { x, y, w, h };
  }
}

async function capture(lang, server) {
  const folder = join(OUT, lang);
  await rm(folder, { recursive: true, force: true });
  await mkdir(folder, { recursive: true });
  const take = new Take(folder);
  const problems = [];
  const browser = await launchBrowser({ lang, args: ["--font-render-hinting=none", "--disable-lcd-text"] });
  const waiting = Object.entries(SCENES);
  const work = async () => {
    for (let next; (next = waiting.shift()); ) {
      const [name, scene] = next;
      try {
        const demo = await openDemo(browser, server, { lang, ...scene.options(lang) });
        await scene.run(demo.page, take);
        const errors = await demo.close();
        if (errors.length) problems.push(`${name} : ${errors.join(" | ")}`);
      } catch (error) {
        problems.push(`${name} : ${error.message}`);
      }
    }
  };
  await Promise.all(Array.from({ length: PAGES }, work));
  await browser.close();
  // Sans lui, rien à assembler : des captures en erreur ne sont jamais reprises par --reuse.
  if (!problems.length) await writeFile(join(folder, "data.json"), JSON.stringify(take.data));
  console.log(`${lang} : ${Object.keys(take.data.shots).length} captures`);
  return problems.map((problem) => `${lang}, ${problem}`);
}

const server = await startServer();
await font("inter");
const problems = [];
for (const lang of process.argv.slice(2)) problems.push(...(await capture(lang, server)));
server.close();
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
