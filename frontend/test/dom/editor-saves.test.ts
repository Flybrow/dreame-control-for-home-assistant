// @vitest-environment happy-dom
// Éditeur de carte : enregistrements successifs, alors que la carte ne montre pas encore le premier
// (ou qu'une carte d'avant arrive en retard) ; formes changées des deux côtés.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import type { DcEditorSection } from "../../src/views/editor-section";
import type { HomeAssistant } from "../../src/ha-types";
import { add, baseModel, message, ofType, root, save, setup, tool } from "./editor-helpers";
import { settle } from "./helpers";
import { fr } from "./fake-hass";

const quad = (x: number, y = 0) => [[x, y], [x + 1000, y], [x + 1000, y + 1000], [x, y + 1000]];
const rect = (x: number, y = 0) => [x, y, x + 1000, y + 1000];
const line = (x: number) => [x, 5000, x + 1000, 5000];
/** Ajoute une forme au point (x, 5000) de la carte. */
const addAt = (el: DcEditorSection, label: string, x: number) => {
  Object.assign(el, { mapView: { centerMm: () => [x, 5000] } });
  return add(el, label);
};
const shown = (el: DcEditorSection) => el.mapState().shapes.map((s) => s.points);
const receive = async (el: DcEditorSection, extra: Record<string, unknown>) => {
  el.model = baseModel(3, extra);
  await el.updateComplete;
};

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));

afterEach(() => {
  document.body.innerHTML = "";
  vi.useRealTimers();
});

describe("deuxième enregistrement, le premier pas encore sur la carte", () => {
  const thresholds = (sent: Record<string, any>[]) => ofType(sent, "map_objects/save").map((m) => m.virtual_thresholds);
  const start = async () => {
    const editor = await setup({ model: baseModel(3, { virtualThresholds: [line(0)] }) });
    await tool(editor.el, fr("tool_threshold"));
    await addAt(editor.el, fr("add_threshold"), 3500);
    await save(editor.el);
    return editor;
  };

  it("seuils : le premier est renvoyé avec le second ; il était effacé, sans un mot", async () => {
    const { el, sent } = await start();
    await addAt(el, fr("add_threshold"), 8500);
    await save(el);
    expect(thresholds(sent)).toEqual([[line(0), line(3000)], [line(0), line(3000), line(8000)]]);
  });

  it("seuils : carte à jour, puis une carte d'avant, arrivée en retard", async () => {
    const { el, sent } = await start();
    await receive(el, { virtualThresholds: [line(0), line(3000)] });
    await addAt(el, fr("add_threshold"), 8500);
    await receive(el, { virtualThresholds: [line(0)] });
    await save(el);
    expect(thresholds(sent)[1]).toEqual([line(0), line(3000), line(8000)]);
    // Hors édition, l'affichage ne recule pas non plus.
    await receive(el, { virtualThresholds: [line(0)] });
    expect(shown(el)).toEqual([line(0), line(3000), line(8000)]);
  });

  it("seuil ajouté puis supprimé aussitôt : il ne revient pas", async () => {
    const { el, sent } = await start();
    el.onShapeDelete(el.mapState().shapes[1]);
    await el.updateComplete;
    await save(el);
    expect(thresholds(sent)[1]).toEqual([line(0)]);
    await receive(el, { virtualThresholds: [line(0), line(3000)] });
    expect(shown(el)).toEqual([line(0)]);
  });

  it("seuil envoyé, sans réponse du robot pour l'instant : pas annoncé enregistré", async () => {
    const { el } = await setup({
      model: baseModel(3, { virtualThresholds: [line(0)] }),
      ws: (m) => (m.type === "dreame_control/map_objects/save" ? { applied: ["thresholds"], confirmed: false } : null),
    });
    await tool(el, fr("tool_threshold"));
    await addAt(el, fr("add_threshold"), 3500);
    await save(el);
    expect(message(el)!.textContent).toBe(fr("saved_unconfirmed"));
  });

  it("zone non confirmée, la suivante enregistrée plus de 20 s après : les deux envoyées", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const { el, sent } = await setup({
      model: baseModel(3, { noGo: [quad(0)] }),
      ws: (m) => (m.type === "dreame_control/restrictions/save" ? { confirmed: false } : null),
    });
    await addAt(el, fr("add_no_go"), 5500);
    await save(el);
    await addAt(el, fr("add_no_go"), 9500);
    vi.setSystemTime(Date.now() + 25_000);
    await receive(el, { noGo: [quad(0)] });
    await save(el);
    expect(ofType(sent, "restrictions/save")[1].zones).toEqual([rect(0), rect(5000, 4500), rect(9000, 4500)]);
    // Toujours rien du robot après le délai : la carte fait foi.
    vi.setSystemTime(Date.now() + 25_000);
    await receive(el, { noGo: [quad(0)] });
    expect(shown(el)).toEqual([rect(0)]);
  });
});

describe("enregistrement déjà vu sur la carte, autre modification commencée ensuite", () => {
  const zones = (sent: Record<string, any>[]) => ofType(sent, "restrictions/save").map((m) => m.zones);
  /** Une 2e zone enregistrée et vue sur la carte, une 3e en cours d'ajout. */
  const start = async (mapFirst = false) => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const shownByMap = { noGo: [quad(0), quad(5000, 4500)] };
    const editor = await setup({
      model: baseModel(3, { noGo: [quad(0)] }),
      // Carte à jour reçue avant la réponse à l'enregistrement.
      ws: async (m) => (mapFirst && m.type === "dreame_control/restrictions/save" ? (await receive(editor.el, shownByMap), null) : null),
    });
    await addAt(editor.el, fr("add_no_go"), 5500);
    await save(editor.el);
    if (!mapFirst) await receive(editor.el, shownByMap);
    await addAt(editor.el, fr("add_no_go"), 9500);
    return editor;
  };
  const later = () => vi.setSystemTime(Date.now() + 600_000);

  it.each([["carte reçue après la réponse", false], ["carte reçue avant la réponse", true]])("supprimée plus tard dans l'appli : elle ne revient pas (%s)", async (_when, mapFirst) => {
    const { el, sent } = await start(mapFirst);
    later();
    await receive(el, { noGo: [quad(0)] });
    await save(el);
    expect(zones(sent)[1]).toEqual([rect(0), rect(9000, 4500)]);
  });

  it("déplacée plus tard dans l'appli : pas en double à son ancienne place", async () => {
    const { el, sent } = await start();
    later();
    await receive(el, { noGo: [quad(0), quad(5000, 7000)] });
    await save(el);
    expect(zones(sent)[1]).toEqual([rect(0), rect(5000, 7000), rect(9000, 4500)]);
  });

  it("supprimée ici, puis recréée ailleurs au même endroit : gardée", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const { el, sent } = await setup({ model: baseModel(3, { noGo: [quad(0), quad(3000)] }) });
    el.onShapeDelete(el.mapState().shapes[0]);
    await el.updateComplete;
    await save(el);
    await receive(el, { noGo: [quad(3000)] });
    await addAt(el, fr("add_no_go"), 9500);
    later();
    await receive(el, { noGo: [quad(3000), quad(0)] });
    await save(el);
    expect(zones(sent)[1]).toEqual([rect(3000), rect(0), rect(9000, 4500)]);
  });

  it.each([["juste après", 0], ["plus tard", 600_000]])("carte provisoire sans aucune zone, %s : aucune n'est effacée", async (_when, wait) => {
    const { el, sent } = await start();
    vi.setSystemTime(Date.now() + wait);
    await receive(el, { noGo: [] });
    await save(el);
    expect(zones(sent)[1]).toEqual([rect(0), rect(5000, 4500), rect(9000, 4500)]);
  });

  it("carte provisoire sans aucune zone, hors modification : l'affichage ne perd pas les anciennes", async () => {
    const { el } = await setup({ model: baseModel(3, { noGo: [quad(0)] }) });
    await addAt(el, fr("add_no_go"), 5500);
    await save(el);
    await receive(el, { noGo: [] });
    expect(shown(el)).toEqual([rect(0), rect(5000, 4500)]);
  });

  it.each([["avant", false], ["après", true]])("étage changé (réponse reçue %s) : ses zones ne sont pas rejouées sur l'autre", async (_when, late) => {
    let answer!: (result: unknown) => void;
    const { el } = await setup({
      model: baseModel(3, { noGo: [quad(0)] }),
      ws: (m) => (late && m.type === "dreame_control/restrictions/save" ? new Promise((resolve) => (answer = resolve)) : null),
    });
    await addAt(el, fr("add_no_go"), 5500);
    await save(el);
    el.model = baseModel(4, { noGo: [quad(8000)] });
    await el.updateComplete;
    if (late) answer(null);
    await settle(el);
    el.model = baseModel(4, { noGo: [quad(8000), quad(2000)] });
    await el.updateComplete;
    expect(shown(el)).toEqual([rect(8000), rect(2000)]);
  });

  it("enregistrement jamais confirmé, modification annulée après le délai : la carte fait foi", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const { el } = await setup({ model: baseModel(3, { noGo: [quad(0)] }) });
    await addAt(el, fr("add_no_go"), 5500);
    await save(el);
    await addAt(el, fr("add_no_go"), 9500);
    later();
    root(el).querySelector<HTMLButtonElement>(`.fold-body.open button[title="${fr("discard")}"]`)!.click();
    await el.updateComplete;
    expect(shown(el)).toEqual([rect(0)]);
  });

  it("seul mur supprimé ailleurs juste après un enregistrement de zone : il ne revient pas, ni n'est renvoyé", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    const wall = [1000, 9000, 3000, 9000];
    const { el, sent } = await setup({ model: baseModel(3, { noGo: [quad(0)], walls: [wall] }) });
    await addAt(el, fr("add_no_go"), 5500);
    await save(el);
    await receive(el, { noGo: [quad(0), quad(5000, 4500)], walls: [wall] });
    await receive(el, { noGo: [quad(0), quad(5000, 4500)], walls: [] });
    expect(shown(el)).not.toContainEqual(wall);
    later(); // robot à sa base : pas d'autre carte d'ici là
    await addAt(el, fr("add_no_go"), 9500);
    await save(el);
    expect(ofType(sent, "restrictions/save")[1].walls).toEqual([]);
  });

  it("toutes les zones supprimées ici : elles ne reviennent pas", async () => {
    const { el } = await setup({ model: baseModel(3, { noGo: [quad(0)] }) });
    el.onShapeDelete(el.mapState().shapes[0]);
    await el.updateComplete;
    await save(el);
    await receive(el, { noGo: [] });
    expect(shown(el)).toEqual([]);
  });
});

describe("tapis tout juste ajouté, retouché pendant l'envoi (jusqu'à 90 s : sauvegarde du robot)", () => {
  /** Le tapis ajouté, tel que le robot le montre ensuite : numéroté, avec un type. */
  const received = {
    carpets: [quad(4500, 4500)],
    carpetEllipses: [false],
    carpetInfo: [{ id: 1, objectType: 1, type: 7, cleaning: 1, x: 5000, y: 5000 }],
  };
  const start = async (touch: (el: DcEditorSection) => void) => {
    let answer!: (result: unknown) => void;
    const { el, sent } = await setup({
      model: baseModel(3, { carpets: [], carpetEllipses: [], carpetInfo: [] }),
      ws: (m) => (m.type === "dreame_control/map_objects/save" ? new Promise((resolve) => (answer = resolve)) : null),
    });
    await tool(el, fr("tool_carpet"));
    await addAt(el, fr("add_carpet"), 5000);
    await save(el);
    touch(el);
    answer({ applied: ["carpets"] });
    await settle(el);
    await receive(el, received);
    await save(el);
    return { el, carpets: ofType(sent, "map_objects/save").map((m) => m.carpets) };
  };

  it("déplacé : envoyé avec le numéro donné par le robot, pas « changé ailleurs »", async () => {
    const { el, carpets } = await start((e) => e.onShapeChange({ ...e.mapState().shapes[0], points: [4800, 4500, 5800, 5500] }));
    expect(carpets).toEqual([[[...rect(4500, 4500), -1, 0, 7]], [[4800, 4500, 5800, 5500, 1, 0, 7]]]);
    expect(message(el)?.textContent).not.toBe(fr("edit_changed_elsewhere"));
  });

  it("supprimé : la suppression est envoyée, il ne revient pas", async () => {
    const { el, carpets } = await start((e) => e.onShapeDelete(e.mapState().shapes[0]));
    expect(carpets[1]).toEqual([]);
    expect(shown(el)).toEqual([]);
  });
});

it("zone supprimée ici, déplacée ailleurs : rien n'est envoyé, et dit (« Enregistré », la zone restait)", async () => {
  const { el, sent } = await setup({ model: baseModel(3, { noGo: [quad(0), quad(9000)] }) });
  el.onShapeDelete(el.mapState().shapes[0]);
  await receive(el, { noGo: [quad(300), quad(9000)] });
  await save(el);
  expect(sent).toEqual([]);
  expect(message(el)!.textContent).toBe(fr("edit_changed_elsewhere"));
});

it("zones restaurées juste après un enregistrement : la carte en retard ne ramène pas la zone enregistrée", async () => {
  vi.stubGlobal("confirm", () => true);
  const snapshot = { id: "s1", ts: 1_765_000_000_000, map_id: 3, floor_key: true, reason: "edit", data: { zones: [rect(0)], no_mops: [], walls: [] } };
  const { el } = await setup({ model: baseModel(3, { noGo: [quad(0)] }), ws: (m) => (m.type === "dreame_control/history/list" ? [snapshot] : null) });
  await addAt(el, fr("add_no_go"), 5500);
  await save(el);
  root(el).querySelector<HTMLButtonElement>(`.fold-body.open button[title="${fr("history")}"]`)!.click();
  await settle(el);
  [...root(el).querySelectorAll<HTMLButtonElement>(".fold-body.open button")].find((b) => b.textContent!.trim() === fr("restore"))!.click();
  await settle(el);
  for (const noGo of [[quad(0)], [quad(0), quad(5000, 4500)]]) {
    await receive(el, { noGo });
    expect(shown(el)).toEqual([rect(0)]);
  }
  vi.unstubAllGlobals();
});
