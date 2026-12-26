// @vitest-environment happy-dom
// Changement de robot pendant deux nettoyages : la progression de A ne reste pas affichée pour B.
import { html } from "lit";
import { afterEach, describe, expect, it } from "vitest";
import type { HomeAssistant } from "../../src/ha-types";
import { ViewBase } from "../../src/views/view-base";

class PView extends ViewBase {
  render() { return html`<div>${this._renderMapLayer(false)}</div>`; }
  get progress() { return this._progress; }
}
customElements.define("dc-test-progress-switch", PView);

const RAW = {
  size: [0, 0, 0, 0, 100, 100, 50, 0, [0, 0, 0, 0], null],
  data: { "1": Array.from({ length: 40 }, (_, y) => [0, y, 100]).flat() },
  map_id: 3,
  segments: [[1, 0, 0, 0, null, 0, 1, [], 0, null, true]],
};
describe("progression et changement de robot", () => {
  // Carte retirée : son animation dessinerait encore après la fin du fichier (erreur sur une machine chargée).
  afterEach(() => document.body.replaceChildren());

  it("la progression d'un robot ne passe pas à l'autre (deux nettoyages en cours)", async () => {
    const subs: Array<{ entry: string; cb: (e: unknown) => void }> = [];
    const hass = {
      language: "fr", locale: { language: "fr" }, user: { is_admin: true }, themes: {},
      states: {
        "vacuum.a": { entity_id: "vacuum.a", state: "cleaning", attributes: { cleaned_area: 8, cleaning_time: 40 } },
        "vacuum.b": { entity_id: "vacuum.b", state: "cleaning", attributes: { cleaned_area: 0.001, cleaning_time: 50 } },
      },
      connection: {
        subscribeMessage: (cb: (e: unknown) => void, msg: { type: string; entry_id: string }) => {
          if (msg.type === "dreame_control/map/subscribe") subs.push({ entry: msg.entry_id, cb });
          return Promise.resolve(async () => undefined);
        },
        addEventListener: () => undefined, removeEventListener: () => undefined,
      },
      callWS: async () => null, callService: async () => undefined,
    } as unknown as HomeAssistant;
    const dev = (e: string) => ({ entry_id: e, name: e, entities: { vacuum: { vacuum: `vacuum.${e}` } } }) as never;
    const view = document.createElement("dc-test-progress-switch") as PView;
    view.hass = hass; view.device = dev("a");
    document.body.append(view);
    await view.updateComplete;
    subs.filter((s) => s.entry === "a").pop()!.cb({ map: RAW, names: {} });
    await view.updateComplete;
    expect(view.progress?.ratio).toBeGreaterThan(0.5);
    view.device = dev("b");
    await view.updateComplete;
    // Avant la carte de B : rien de A.
    expect(view.progress).toBeUndefined();
    subs.filter((s) => s.entry === "b").pop()!.cb({ map: RAW, names: {} });
    await view.updateComplete;
    expect(view.progress?.ratio).toBeLessThan(0.5);
  });
});
