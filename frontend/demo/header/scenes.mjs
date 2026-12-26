// Écrans de l'en-tête : pour chacun, ses captures et les positions utiles à l'assemblage (boutons, zone,
// trajet à l'écran). Le trajet, le robot et l'anneau qui tourne sont retirés des images : ils sont
// dessinés et animés par-dessus (scripts/readme_header/).

import { headerMap, mm, OFFICE_ZONE, pastPaths } from "./map.mjs";
import { sleep, VIEW } from "./page.mjs";
import { NEW_ZONE, pathData, poseAt, robotKeys, RUN_END, START, TIMES, walked, ZIGZAG } from "./timeline.mjs";

const { width: W, height: H } = VIEW;
/** Colonne de gauche : seule partie comparée quand la carte ne change pas. */
const LEFT = 420;
const [FROM_TILT, TO_TILT] = TIMES.tilt;
const ZONES = [OFFICE_ZONE, NEW_ZONE];

const cleaning = (cleaned_area, cleaning_time, battery) => ({ cleaned_area, cleaning_time, battery });
const mapAt = (lang, t, zones) => headerMap(lang, { paths: [walked(t)], robot: poseAt(t), zones });
const center = (r) => [r.x + r.w / 2, r.y + r.h / 2];

const rect = (page, selector) => page.evaluate((s) => box(deep(s)), selector);
/** Bas des onglets : haut du contenu. */
const contentTop = async (page) => {
  const tabs = await rect(page, ".page-tabs");
  return tabs.y + tabs.h;
};
const content = (top, width = W) => ({ x: 0, y: top, w: width, h: H - top });
/** Rectangle entier autour d'un élément. */
const around = (r) => ({ x: Math.floor(r.x), y: Math.floor(r.y), w: Math.ceil(r.w) + 1, h: Math.ceil(r.h) + 1 });
/** Souris hors des éléments qui changent au survol. */
const leave = async (page) => {
  await page.mouse.move(700, H - 10);
  await sleep(200);
};

const hideLive = (page) =>
  page.evaluate(() => {
    styleIn(deep("dc-map-view"), ".overlay path{display:none}.marker.robot{display:none}");
    const ring = deep("dc-robot-ring");
    if (ring) styleIn(ring, ".spin{display:none}");
  });

/** Points de la carte (cases) en pixels de la page, vue inclinée comprise. */
const project = (page, cells) =>
  page.evaluate((points) => {
    const view = deep("dc-map-view");
    const { x: left, y: top } = view.getBoundingClientRect();
    const [flat, tilt] = [view._matrix(), view._tiltMatrix()];
    return points.map((point) => {
      const [x, y] = view._project(flat, ...point);
      if (!tilt) return [left + x, top + y];
      const p = tilt.transformPoint(new DOMPoint(x, y, 0, 1));
      return [left + p.x / p.w, top + p.y / p.w];
    });
  }, cells.map(mm));

/** Trajet à l'écran et images clés du robot entre deux instants. */
const livePath = async (page, from, to) => {
  const zigzag = await project(page, ZIGZAG);
  return { start: pathData(await project(page, START)), path: pathData(zigzag), ...robotKeys(zigzag, from, to) };
};

/** Robot posé sur la carte inclinée : déformation d'un cercle au milieu du salon (matrice 2 × 2). */
const flattening = (page) =>
  page.evaluate((middle) => {
    const view = deep("dc-map-view");
    const [x, y] = view._project(view._matrix(), ...middle);
    const tilt = view._tiltMatrix();
    const at = (a, b) => {
      const p = tilt.transformPoint(new DOMPoint(a, b, 0, 1));
      return [p.x / p.w, p.y / p.w];
    };
    const [o, dx, dy] = [at(x, y), at(x + 1, y), at(x, y + 1)];
    return [dx[0] - o[0], dx[1] - o[1], dy[0] - o[0], dy[1] - o[1]];
  }, mm([40, 37]));

/** Étiquette de la pièce en cours, seule sur fond transparent : reposée au-dessus du trajet. À faire en dernier. */
const currentLabel = async (page, take, name) => {
  const r = await page.evaluate(() => {
    const label = deep(".label.current");
    for (const el of [document.body, document.documentElement]) el.style.background = "transparent";
    document.body.style.visibility = "hidden";
    label.style.visibility = "visible";
    styleIn(deep("dc-map-view"), ".label.current .pulse{visibility:visible}");
    return { ...box(label), pulse: box(label.querySelector(".pulse")) };
  });
  await take.shot(page, name, { x: Math.floor(r.x) - 4, y: Math.floor(r.y) - 4, w: Math.ceil(r.w) + 9, h: Math.ceil(r.h) + 9 }, { omitBackground: true });
  take.data.labels[name] = center(r.pulse);
};

/** Page sans carte, capturée en entier : elle défile dans l'en-tête. */
const wholePage = (tab, name) => ({
  options: (lang) => ({ tab, map: mapAt(lang, 0) }),
  async run(page, take) {
    const size = await page.evaluate(() => {
      const el = deep(".content.no-map");
      return { top: el.getBoundingClientRect().y, height: Math.ceil(el.scrollHeight) };
    });
    await page.setViewport({ ...VIEW, height: Math.ceil(size.top + size.height) });
    await sleep(500);
    await take.shot(page, name, { x: 0, y: size.top, w: W, h: size.height });
  },
});

export const SCENES = {
  control: {
    options: (lang) => ({ tab: 0, map: mapAt(lang, 0), robot: cleaning(9, 11, 86) }),
    async run(page, take) {
      const { data } = take;
      data.tabs = await page.evaluate(() => deepAll(".page-tabs button").map((b) => ({ ...box(b), icon: b.querySelector("svg path").getAttribute("d") })));
      data.top = await contentTop(page);
      await hideLive(page);
      await take.shot(page, "control", content(data.top));
      data.ring = await rect(page, "dc-robot-ring");
      data.buttons.tilt = center(await rect(page, "button.tilt"));
      data.paths.flat = await livePath(page, -TIMES.slide, RUN_END);
      data.cell = await page.evaluate(() => deep("dc-map-view")._matrix().a * deep("dc-map-view").model.scale);
      // Bandeau : onglets tous éteints, puis chacun allumé (sans le trait, dessiné à part).
      const lit = (index) => page.evaluate((k) => deepAll(".page-tabs button").forEach((b, i) => {
        b.classList.toggle("on", i === k);
        b.style.borderBottomColor = "transparent";
      }), index);
      await lit(-1);
      await take.shot(page, "head", { x: 0, y: 0, w: W, h: data.top });
      for (const [i, tab] of data.tabs.entries()) {
        await lit(i);
        await take.shot(page, `tab${i}`, { ...around(tab), h: 44 });
      }
      await currentLabel(page, take, "flat");
    },
  },
  later: {
    options: (lang) => ({ tab: 0, map: mapAt(lang, 5), robot: cleaning(10, 12, 85) }),
    async run(page, take) {
      await hideLive(page);
      await take.shot(page, "control-later", content(await contentTop(page), LEFT));
    },
  },
  tilting: {
    options: (lang) => ({ tab: 0, map: mapAt(lang, FROM_TILT), robot: cleaning(9, 11, 86) }),
    async run(page, take) {
      const drawn = () => page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
      await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "no-preference" }]);
      await page.evaluate(() => {
        // Très ralentie, puis figée et avancée à la main : jamais finie avant la capture, même sur un ordinateur chargé.
        styleIn(deep("dc-map-view"), ".labels{opacity:0!important}.world{transition-duration:3600s!important}");
        deep("button.tilt").click();
      });
      await drawn();
      const running = await page.evaluate(() => {
        window.tilting = deep("dc-map-view").shadowRoot.querySelector(".world").getAnimations();
        window.tilting.forEach((a) => a.pause());
        return window.tilting.length;
      });
      if (running !== 1) throw new Error(`bascule 3D : ${running} transition(s)`);
      const duration = await page.evaluate(() => window.tilting[0].effect.getComputedTiming().duration);
      await sleep(500);
      const card = around(await rect(page, ".map-card"));
      for (let i = 0; i < TIMES.tiltFrames; i++) {
        await page.evaluate((t) => window.tilting.forEach((a) => (a.currentTime = t)), (duration * (i + 0.5)) / TIMES.tiltFrames);
        await drawn();
        await take.shot(page, `tilt${i}`, card);
      }
    },
  },
  tilted: {
    options: (lang) => ({ tab: 0, map: mapAt(lang, 5), robot: cleaning(9, 11, 86), tilt: true }),
    async run(page, take) {
      await hideLive(page);
      await take.shot(page, "control-3d", around(await rect(page, ".map-card")));
      take.data.paths.tilted = { ...(await livePath(page, TO_TILT, TIMES.slides[0] + TIMES.slide)), flattening: await flattening(page) };
      await currentLabel(page, take, "tilted");
    },
  },
  editor: {
    options: (lang) => ({ tab: 1, map: mapAt(lang, 8), robot: cleaning(9, 11, 86) }),
    async run(page, take) {
      const { data } = take;
      await page.click(">>> dc-editor-section >>> .segmented button:nth-child(1)");
      await sleep(300);
      await hideLive(page);
      const top = await contentTop(page);
      await take.shot(page, "editor", content(top));
      data.buttons.add = center(await page.evaluate(() => box(deep("dc-editor-section").shadowRoot.querySelector(".btn.outline"))));
      await page.mouse.click(...data.buttons.add);
      await sleep(400);
      await leave(page);
      // Zone ajoutée (coins à l'écran), glissée jusqu'à sa place, puis enregistrée.
      data.zone = await page.evaluate(() => {
        const { x, y } = deep("dc-map-view").getBoundingClientRect();
        const added = [...deep(".shapes").querySelectorAll("polygon.body")].at(-1);
        return added.getAttribute("points").trim().split(/\s+/).map((p) => p.split(",").map(Number)).map((p) => [p[0] + x, p[1] + y]);
      });
      await take.shot(page, "editor-added", content(top, LEFT));
      const [a, b] = await project(page, [NEW_ZONE.slice(0, 2), NEW_ZONE.slice(2)]);
      const middle = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      const [from, to] = (data.drag = [middle(data.zone[0], data.zone[2]), middle(a, b)]);
      await page.mouse.move(...from);
      await page.mouse.down();
      await page.mouse.move(...to, { steps: 12 });
      await page.mouse.up();
      await sleep(300);
      data.buttons.save = center(await rect(page, ".btn.primary.big"));
      await page.mouse.click(...data.buttons.save);
      await sleep(500);
      await leave(page);
      await take.shot(page, "editor-saved", content(top, LEFT));
    },
  },
  schedules: {
    options: (lang) => ({ tab: 2, map: mapAt(lang, 14, ZONES), robot: cleaning(13, 16, 82) }),
    async run(page, take) {
      await page.click(">>> dc-schedules-section >>> button.fold");
      await sleep(500);
      await hideLive(page);
      const top = await contentTop(page);
      await take.shot(page, "schedules", content(top));
      take.data.buttons.toggle = center(
        await page.evaluate(() => {
          const switches = [...deep("dc-schedules-section").shadowRoot.querySelectorAll('[role="switch"], .switch')];
          return box(switches.find((s) => s.getAttribute("aria-checked") === "false" || s.querySelector("input")?.checked === false));
        }),
      );
      await page.evaluate(() => {
        const panel = document.querySelector("dreame-control-panel");
        const id = "automation.robot_week_end";
        panel.hass = { ...panel.hass, states: { ...panel.hass.states, [id]: { ...panel.hass.states[id], state: "on" } } };
      });
      await sleep(700);
      await take.shot(page, "schedules-on", content(top, LEFT));
    },
  },
  settings: wholePage(3, "settings"),
  care: wholePage(4, "care"),
  history: {
    options: (lang) => ({
      tab: 5,
      map: mapAt(lang, -TIMES.slide),
      robot: cleaning(9, 11, 86),
      past: headerMap(lang, { paths: pastPaths(NEW_ZONE), robot: [118, 9, 90], zones: ZONES }),
    }),
    async run(page, take) {
      const top = await contentTop(page);
      await take.shot(page, "history", content(top));
      take.data.buttons.entry = center(await rect(page, ".item.clickable"));
      await page.click(">>> dc-history-section >>> .item.clickable");
      await sleep(900);
      await leave(page);
      await take.shot(page, "history-open", content(top));
    },
  },
};
