// @vitest-environment happy-dom
// Une demande de rechargement reçue pendant un chargement n'est pas perdue ; un panneau ou une
// carte retirés de la page n'écoutent plus la connexion de Home Assistant.

import { afterEach, describe, expect, it, vi } from "vitest";

const calls: Array<(list: unknown[]) => void> = [];
vi.mock("../src/api", () => ({
  DEVICES_CHANGED: "dc-devices-changed",
  devicesStale: () => false,
  keepStarting: (_hass: unknown, list: unknown[]) => list,
  loadDevices: () => new Promise((resolve) => calls.push(resolve)),
}));
vi.mock("../src/update-check", () => ({ watchUpdates: () => undefined, unwatchUpdates: () => undefined }));

const { DevicesController } = await import("../src/devices-controller");

const host = () => {
  /** Écouteurs « ready » posés sur la connexion (reconnexion à HA). */
  const ready = new Set<() => void>();
  return {
    ready,
    hass: { connection: { addEventListener: (_: string, fn: () => void) => ready.add(fn), removeEventListener: (_: string, fn: () => void) => ready.delete(fn) } },
    isConnected: true,
    addController: () => undefined,
    requestUpdate: (): void => undefined,
  };
};

/** Contrôleurs du test : ils écoutent la page, comme ceux des tests d'avant sinon. */
const started: InstanceType<typeof DevicesController>[] = [];
const control = (h: ReturnType<typeof host>) => {
  const ctrl = new DevicesController(h as never);
  started.push(ctrl);
  return ctrl;
};
afterEach(() => {
  started.splice(0).forEach((ctrl) => ctrl.hostDisconnected());
  calls.length = 0;
});

describe("DevicesController", () => {
  it("demande explicite pendant un chargement : la liste est relue ensuite", async () => {
    const h = host();
    const ctrl = control(h);
    ctrl.hostConnected();
    ctrl.hostUpdate(); // premier chargement
    expect(calls).toHaveLength(1);
    window.dispatchEvent(new Event("dc-devices-changed")); // la bascule a renommé les entités pendant ce chargement
    expect(calls).toHaveLength(1);
    calls[0](["ancienne liste"]);
    await vi.waitFor(() => expect(calls).toHaveLength(2));
    calls[1](["nouvelle liste"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["nouvelle liste"]));
  });

  it("connexion à Home Assistant rétablie (redémarrage) : la liste est relue", async () => {
    const h = host();
    const ctrl = control(h);
    ctrl.hostConnected();
    ctrl.hostUpdate();
    calls[0](["avant"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["avant"]));
    for (const listener of h.ready) listener();
    expect(calls).toHaveLength(2);
    calls[1](["après"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["après"]));
  });

  it("retiré de la page : une demande de rechargement ne le concerne plus, jusqu'à son retour", async () => {
    const h = host();
    const ctrl = control(h);
    ctrl.hostConnected();
    ctrl.hostUpdate();
    calls[0](["liste"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["liste"]));
    h.isConnected = false;
    ctrl.hostDisconnected();
    window.dispatchEvent(new Event("dc-devices-changed"));
    expect(calls).toHaveLength(1);
    h.isConnected = true;
    ctrl.hostConnected();
    window.dispatchEvent(new Event("dc-devices-changed"));
    expect(calls).toHaveLength(2);
  });

  it("retiré de la page avant l'arrivée de la liste : la connexion n'est plus écoutée, sauf s'il revient", async () => {
    const h = host();
    const ctrl = control(h);
    // Rendu de l'hôte à chaque demande, comme le fait Lit (même hors de la page).
    h.requestUpdate = () => ctrl.hostUpdate();
    ctrl.hostConnected();
    ctrl.hostUpdate();
    h.isConnected = false;
    ctrl.hostDisconnected();
    calls[0](["liste"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["liste"]));
    expect(h.ready.size).toBe(0);
    h.isConnected = true;
    ctrl.hostConnected();
    expect(h.ready.size).toBe(1);
  });
});
