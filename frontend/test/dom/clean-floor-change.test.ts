// @vitest-environment happy-dom
// Nettoyage, autre étage affiché : zones et point visé de l'ancien étage oubliés (pour les pièces,
// voir clean-section-more.test.ts).

import { afterEach, beforeAll, expect, it } from "vitest";
import { loadLanguage } from "../../src/i18n";
import type { MapTapDetail } from "../../src/map/map-view";
import { MapModel, type RawMap } from "../../src/map/model";
import "../../src/views/clean-section";
import type { DcCleanSection } from "../../src/views/clean-section";
import { settle } from "./helpers";
import { FR, buttonText, entity, fakeDevice, fakeHass, fr } from "./fake-hass";

/** Étage enregistré et numéro de la carte en direct (il change d'un nettoyage à l'autre). */
const floor = (saved_map_id: number, map_id: number) =>
  new MapModel({ size: [0, 0, 0, 0, 100, 100, 50, 0, [0, 0, 0, 0], null], data: { "1": [0, 0, 100] }, map_id, saved_map_id, segments: [] } as unknown as RawMap, {});

beforeAll(() => loadLanguage(FR));
afterEach(() => {
  document.body.innerHTML = "";
});

it.each(["mode_zone", "mode_point"] as const)("autre étage affiché, « %s » : la zone ou le point de l'ancien étage est oublié (le robot irait au mauvais endroit)", async (mode) => {
  const { hass } = fakeHass({ states: [entity("vacuum.robot", "docked")] });
  const el = document.createElement("dc-clean-section") as DcCleanSection;
  Object.assign(el, { hass, device: fakeDevice({ vacuum: { vacuum: "vacuum.robot" } }), model: floor(3, 17), mapView: { centerMm: () => [2000, 2000] } });
  document.body.append(el);
  await settle(el);
  buttonText(el.shadowRoot!, fr(mode))!.click();
  if (mode === "mode_point") el.onMapTap({ room: 0, mm: [700, 700] } as MapTapDetail);
  await settle(el);
  expect(el.mapState().shapes).toHaveLength(1);
  // Carte en direct renumérotée, même étage : la sélection reste.
  el.model = floor(3, 18);
  await settle(el);
  expect(el.mapState().shapes).toHaveLength(1);
  el.model = floor(4, 19);
  await settle(el);
  expect(el.mapState().shapes).toEqual([]);
});
