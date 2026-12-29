// @vitest-environment happy-dom
// Vue de l'aspirateur, ce qui protège d'une fausse manœuvre : onglet quitté avec des modifications,
// autre robot, appui long sur un aperçu, tâche en cours remplacée, routeur, onglet du navigateur
// caché dès l'ouverture.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import { MapModel, type Obstacle, type RawMap } from "../../src/map/model";
import { DEFAULT_MAP_STATE, type SectionBase } from "../../src/views/section";
import "../../src/views/vacuum-view";
import type { DcVacuumView } from "../../src/views/vacuum-view";
import { settle } from "./helpers";
import { FR, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

const RAW = {
  size: [0, 0, 0, 0, 100, 100, 50, 0, [0, 0, 0, 0], null],
  data: { "1": [0, 0, 100] },
  // Carte en direct (17) numérotée autrement que son étage enregistré (3) : cas normal d'un robot.
  map_id: 17,
  saved_map_id: 3,
  segments: [[1, 0, 0, 0, null, 0, 1, [], 0, null, true]],
} as unknown as RawMap;

const robot = (entry: string, capabilities: Record<string, unknown> = {}) =>
  fakeDevice({ vacuum: { vacuum: `vacuum.${entry}` }, camera: { map_map: `camera.${entry}_map` } }, { entry_id: entry, capabilities } as never);

const mount = async (opts: { state?: string; admin?: boolean; wifi?: boolean; tabs?: string[] } = {}) => {
  const fake = fakeHass({
    states: [
      ...["e1", "e2"].map((e) => entity(`vacuum.${e}`, opts.state ?? "docked", { started: false })),
      entity("camera.e1_map", "idle", { access_token: "jeton" }),
    ],
    admin: opts.admin,
  });
  const el = document.createElement("dc-vacuum-view") as DcVacuumView;
  Object.assign(el, { hass: fake.hass, device: robot("e1", { wifi_map: !!opts.wifi, ai_detection: true }), tabs: opts.tabs ?? ["clean", "history"] });
  document.body.append(el);
  await settle(el);
  return { el, ...fake };
};
type Mounted = Awaited<ReturnType<typeof mount>>;
const $ = <T extends Element = HTMLElement>(el: DcVacuumView, sel: string) => el.shadowRoot!.querySelector<T>(sel);
const section = (el: DcVacuumView) => $<SectionBase>(el, "#panel .section")!;
const tabs = (el: DcVacuumView) => [...el.shadowRoot!.querySelectorAll<HTMLButtonElement>('[role="tab"]')];
const sendMap = async ({ el, subscribeMessage }: Mounted, patch: Partial<RawMap> = {}) => {
  subscribeMessage.mock.calls.filter(([, msg]) => msg.type === "dreame_control/map/subscribe").pop()![0]({ map: { ...RAW, ...patch }, names: { "1": "Salon" } });
  await settle(el);
};
/** Appui long sur la pièce 1 de la carte affichée. */
const hold = async (el: DcVacuumView) => {
  $(el, "dc-map-view")!.dispatchEvent(new CustomEvent("map-hold", { detail: { room: 1, mm: [1200, -300], x: 40, y: 50 } }));
  await settle(el);
  return [...el.shadowRoot!.querySelectorAll<HTMLButtonElement>(".hold-menu button")];
};

/** L'onglet montre une autre carte que celle du robot (nettoyage passé, version de récupération). */
const showPreview = async (el: DcVacuumView) => {
  section(el).mapState = () => ({ ...DEFAULT_MAP_STATE, override: { model: new MapModel({ ...RAW, map_id: 9 }, {}), label: "Nettoyage passé" } });
  el.requestUpdate();
  await settle(el);
};

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  document.body.innerHTML = "";
  Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
});

describe("onglet quitté avec des modifications non enregistrées", () => {
  it("l'utilisateur confirme ; refusé : l'onglet et ses modifications restent", async () => {
    const { el } = await mount();
    const before = section(el);
    before.isDirty = () => true;
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    tabs(el)[1].click();
    await settle(el);
    expect(confirm).toHaveBeenCalledWith(fr("unsaved_confirm"));
    expect(tabs(el)[0].getAttribute("aria-selected")).toBe("true");
    expect(section(el)).toBe(before);
    confirm.mockReturnValue(true);
    tabs(el)[1].click();
    await settle(el);
    expect(tabs(el)[1].getAttribute("aria-selected")).toBe("true");
  });

  it("rien à perdre : aucune question", async () => {
    const { el } = await mount();
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    tabs(el)[1].click();
    await settle(el);
    expect(confirm).not.toHaveBeenCalled();
    expect(tabs(el)[1].getAttribute("aria-selected")).toBe("true");
  });
});

describe("autre robot", () => {
  it("onglet neuf : ni pièce choisie ni brouillon de l'ancien robot", async () => {
    const mounted = await mount();
    const { el } = mounted;
    await sendMap(mounted);
    const before = section(el) as SectionBase & { selectRoom(id: number): void };
    before.selectRoom(1);
    expect(before.mapState().selected.size).toBe(1);
    el.device = robot("e2");
    await settle(el);
    await sendMap(mounted);
    expect(section(el)).not.toBe(before);
    expect(section(el).mapState().selected.size).toBe(0);
  });
});

describe("zones et image de fond gardées par Home Assistant", () => {
  it("rangées par étage enregistré (3) : sur la carte et dans l'onglet, quel que soit le numéro de la carte en direct", async () => {
    const mounted = await mount();
    const { el, subscribeMessage } = mounted;
    await sendMap(mounted);
    const zone = { id: "abc123", name: "Table", x: 0, y: 0, width: 1000, height: 800, angle: 0 };
    subscribeMessage.mock.calls.find(([, msg]) => msg.type === "dreame_control/local_map/subscribe")![0]({ floors: { "3": { zones: [zone] }, "17": {} } });
    await settle(el);
    expect($<HTMLElement & { cleaningZones: unknown }>(el, "dc-map-view")!.cleaningZones).toEqual([zone]);
    expect(section(el).localFloor.zones).toEqual([zone]);
  });
});

describe("appui long sur la carte", () => {
  it("aperçu d'une autre carte (historique, récupération) : aucune action, ses pièces ne sont pas celles du robot", async () => {
    const mounted = await mount();
    const { el } = mounted;
    await sendMap(mounted);
    await showPreview(el);
    expect(await hold(el)).toHaveLength(0);
  });

  it("menu ouvert : gardé quand la carte en direct est renumérotée, fermé quand l'étage change", async () => {
    const mounted = await mount();
    const { el } = mounted;
    await sendMap(mounted);
    expect((await hold(el)).length).toBeGreaterThan(0);
    await sendMap(mounted, { map_id: 18 });
    expect($(el, ".hold-menu")).not.toBeNull();
    await sendMap(mounted, { map_id: 19, saved_map_id: 4 });
    expect($(el, ".hold-menu")).toBeNull();
  });

  it.each(["clean_this_room", "go_here", "clean_spot"] as const)("tâche en cours, « %s » : confirmation, refusée rien n'est envoyé", async (label) => {
    const mounted = await mount({ state: "cleaning" });
    await sendMap(mounted);
    const confirm = vi.fn(() => false);
    vi.stubGlobal("confirm", confirm);
    (await hold(mounted.el)).find((b) => b.textContent!.trim() === fr(label))!.click();
    expect(confirm).toHaveBeenCalledWith(fr("replace_task_confirm"));
    expect(mounted.callService).not.toHaveBeenCalled();
  });

  it("« Ajouter à la sélection » depuis un autre onglet : Nettoyage s'ouvre, la pièce y est choisie", async () => {
    const mounted = await mount();
    const { el } = mounted;
    await sendMap(mounted);
    tabs(el)[1].click();
    await settle(el);
    (await hold(el)).find((b) => b.textContent!.trim() === fr("add_to_selection"))!.click();
    await settle(el, 12);
    expect(tabs(el)[0].getAttribute("aria-selected")).toBe("true");
    expect([...section(el).mapState().selected]).toEqual([1]);
  });

  it.each([
    ["administrateur", true, ["clean", "edit"], true],
    ["autre utilisateur", false, ["clean", "edit"], false],
    ["autre utilisateur, carte limitée à l'Édition", false, ["edit"], false],
  ])("%s : « Réglages » de la pièce proposés seulement si l'onglet Édition lui est ouvert", async (_who, admin, onlyTabs, shown) => {
    const mounted = await mount({ admin, tabs: onlyTabs });
    await sendMap(mounted);
    const labels = (await hold(mounted.el)).map((b) => b.textContent!.trim());
    expect(labels).toContain(fr("clean_this_room"));
    expect(labels.includes(fr("room_menu_settings"))).toBe(shown);
  });

  it.each([
    [true, true],
    [false, false],
  ])("robot avec carte Wi-Fi, administrateur %s : « Placer le routeur ici » %s", async (admin, shown) => {
    const mounted = await mount({ admin, wifi: true });
    await sendMap(mounted);
    const labels = (await hold(mounted.el)).map((b) => b.textContent!.trim());
    expect(labels).toContain(fr("go_here"));
    expect(labels.includes(fr("router_here"))).toBe(shown);
  });
});

describe("obstacle touché sur la carte", () => {
  it.each([
    ["carte du robot, administrateur", { admin: true, preview: false }, { photo: true, ignore: true }],
    ["carte du robot, autre utilisateur", { admin: false, preview: false }, { photo: true, ignore: false }],
    ["carte d'un nettoyage passé : ni photo d'un autre obstacle, ni action sur le robot", { admin: true, preview: true }, { photo: false, ignore: false }],
  ])("%s", async (_title, { admin, preview }, expected) => {
    const mounted = await mount({ admin });
    const { el } = mounted;
    await sendMap(mounted);
    if (preview) await showPreview(el);
    const obstacle = { key: "o1", x: 1200, y: -300, type: 1, hasPicture: true, ignoreStatus: 0 } as Obstacle;
    $(el, "dc-map-view")!.dispatchEvent(new CustomEvent("obstacle-tap", { detail: obstacle }));
    await settle(el);
    expect($(el, ".popup")).not.toBeNull();
    expect({ photo: !!$(el, ".popup img"), ignore: !!$(el, ".popup .obstacle-ignore") }).toEqual(expected);
  });
});

describe("onglet du navigateur caché dès l'ouverture", () => {
  it("aucun « visibilitychange » ne viendra : le flux de carte est quand même coupé après 30 s", async () => {
    vi.useFakeTimers();
    Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
    const { hass, subscribeMessage } = fakeHass({ states: [entity("vacuum.e1", "docked")] });
    const unsub = vi.fn(async () => undefined);
    subscribeMessage.mockImplementation(async () => unsub);
    const el = document.createElement("dc-vacuum-view") as DcVacuumView;
    Object.assign(el, { hass, device: robot("e1") });
    document.body.append(el);
    await vi.advanceTimersByTimeAsync(29_000);
    expect(subscribeMessage).toHaveBeenCalled();
    expect(unsub).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1_000);
    expect(unsub).toHaveBeenCalled();
  });
});
