// @vitest-environment happy-dom
// Télécommande, tout ce qui doit arrêter le robot : écran éteint pendant l'appui, geste interrompu
// par le navigateur, robot lent à répondre. Et le sens de rotation.

import { afterEach, beforeAll, beforeEach, expect, it, vi } from "vitest";
import { loadLanguage } from "../../src/i18n";
import "../../src/views/remote-control";
import { FR, fakeHass } from "./fake-hass";

const mount = async (callService: (...args: unknown[]) => Promise<unknown>) => {
  const fake = fakeHass({ callService });
  const el = document.createElement("dc-remote") as HTMLElement & { updateComplete: Promise<boolean> };
  Object.assign(el, { hass: fake.hass, entityId: "vacuum.robot" });
  document.body.append(el);
  await el.updateComplete;
  const pad = el.shadowRoot!.querySelector<HTMLElement>(".pad")!;
  const key = (type: string, code = "ArrowUp") => pad.dispatchEvent(new KeyboardEvent(type, { key: code, code, bubbles: true }));
  /** Vitesses envoyées au robot, dans l'ordre (0 : arrêt). */
  const speeds = () => fake.callService.mock.calls.map(([, , data]) => (data as { velocity: number }).velocity);
  const turns = () => fake.callService.mock.calls.map(([, , data]) => Math.sign((data as { rotation: number }).rotation));
  return { pad, key, speeds, turns };
};
const later = (ms: number) => vi.advanceTimersByTimeAsync(ms);

beforeAll(() => loadLanguage(FR));
beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
  Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
});

it.each([
  ["ArrowRight", -1],
  ["ArrowLeft", 1],
])("%s : le robot tourne de ce côté (rotation négative vers la droite)", async (code, sign) => {
  const { key, turns } = await mount(async () => undefined);
  key("keydown", code);
  await later(0);
  expect(turns()).toEqual([sign]);
});

it("écran éteint ou autre onglet pendant l'appui : le robot s'arrête", async () => {
  const { key, speeds } = await mount(async () => undefined);
  key("keydown");
  await later(400);
  expect(speeds()).toEqual([300, 300]);
  Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
  document.dispatchEvent(new Event("visibilitychange"));
  await later(2000);
  expect(speeds()).toEqual([300, 300, 0]);
});

it.each(["pointercancel", "lostpointercapture"])("geste interrompu par le navigateur (%s) : le robot s'arrête", async (type) => {
  const { pad, key, speeds } = await mount(async () => undefined);
  key("keydown");
  await later(0);
  pad.dispatchEvent(new Event(type));
  await later(2000);
  expect(speeds()).toEqual([300, 0]);
});

it("robot lent à répondre : un seul mouvement en attente (sinon il suivrait le doigt de plus en plus tard)", async () => {
  const answers: Array<() => void> = [];
  const { key, speeds } = await mount(() => new Promise<void>((r) => answers.push(r)));
  key("keydown");
  await later(2000);
  // Premier ordre sans réponse : les cinq répétitions suivantes n'en font qu'une.
  expect(speeds()).toEqual([300]);
  answers[0]();
  await later(0);
  answers[1]();
  await later(0);
  expect(speeds()).toEqual([300, 300]);
});

it("relâché pendant qu'un mouvement attend son tour : il n'est plus envoyé, l'arrêt si", async () => {
  const answers: Array<() => void> = [];
  const { key, speeds } = await mount(() => new Promise<void>((r) => answers.push(r)));
  key("keydown");
  await later(400);
  key("keyup");
  answers[0]();
  await later(0);
  expect(speeds()).toEqual([300, 0]);
});
