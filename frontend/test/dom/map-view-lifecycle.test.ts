// @vitest-environment happy-dom
// Carte retirée de la page (mémoire rendue), et pincement commencé sur une zone.

import { afterEach, expect, it } from "vitest";
import "../../src/map/map-view";
import type { DcMapView } from "../../src/map/map-view";
import { MapModel, type RawMap } from "../../src/map/model";
import { readPalette } from "../../src/map/palette";
import type { Shape } from "../../src/map/shapes";

const RAW = { size: [0, 0, 0, 0, 100, 100, 50, 0, [0, 0, 0, 0], null], data: { "1": [0, 0, 100] }, map_id: 1, segments: [] } as unknown as RawMap;
const ZONE: Shape = { id: "z", kind: "rect", style: "zone", points: [1000, 1000, 2000, 2000] };

const mount = async () => {
  const view = document.createElement("dc-map-view") as DcMapView;
  Object.assign(view, { model: new MapModel(RAW, {}), palette: readPalette(document.body, false), shapes: [ZONE], cooperative: true });
  document.body.append(view);
  await view.updateComplete;
  return view;
};

afterEach(() => {
  document.body.innerHTML = "";
});

it("carte retirée de la page : mémoire des canvas rendue tout de suite (limitée sur iPhone, la carte resterait vide)", async () => {
  const view = await mount();
  const canvases = [...view.shadowRoot!.querySelectorAll("canvas")];
  expect(canvases.length).toBeGreaterThan(1);
  for (const canvas of canvases) canvas.width = canvas.height = 100;
  view.remove();
  expect(canvases.map((canvas) => [canvas.width, canvas.height])).toEqual(canvases.map(() => [0, 0]));
});

it("zone tenue d'un doigt, second doigt posé : le pincement zoome toujours la carte", async () => {
  const view = await mount();
  const body = view.shadowRoot!.querySelector("polygon.body")!;
  (body as Element & { setPointerCapture?: () => void }).setPointerCapture = () => undefined;
  const scale = () => (view as unknown as { _scale: number })._scale;
  const pinch = (type: string, gap: number) => {
    const ev = new Event(type, { bubbles: true, cancelable: true, composed: true });
    Object.defineProperty(ev, "touches", { value: [100, 100 + gap].map((clientX) => ({ target: body, clientX, clientY: 100 })) });
    body.dispatchEvent(ev);
  };
  body.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, composed: true, pointerId: 1, clientX: 100, clientY: 100, pointerType: "touch" }));
  const before = scale();
  pinch("touchstart", 50);
  pinch("touchmove", 100);
  expect(scale()).toBeGreaterThan(before);
});
