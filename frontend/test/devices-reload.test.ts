// Une demande de rechargement reçue pendant un chargement n'est pas perdue ; un panneau ou une
// carte retirés de la page n'écoutent plus la connexion de Home Assistant.

import { describe, expect, it, vi } from "vitest";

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
  const listeners = new Map<string, () => void>();
  /** Écouteurs « ready » posés sur la connexion (reconnexion à HA). */
  const ready = new Set<() => void>();
  return {
    ready,
    hass: { connection: { addEventListener: (_: string, fn: () => void) => ready.add(fn), removeEventListener: (_: string, fn: () => void) => ready.delete(fn) } },
    isConnected: true,
    addController: () => undefined,
    requestUpdate: (): void => undefined,
    addEventListener: (type: string, fn: () => void) => listeners.set(type, fn),
    removeEventListener: () => undefined,
    fire: (type: string) => listeners.get(type)?.(),
  };
};

describe("DevicesController", () => {
  it("demande explicite pendant un chargement : la liste est relue ensuite", async () => {
    const h = host();
    const ctrl = new DevicesController(h as never);
    ctrl.hostConnected();
    ctrl.hostUpdate(); // premier chargement
    expect(calls).toHaveLength(1);
    h.fire("dc-devices-changed"); // la bascule a renommé les entités pendant ce chargement
    expect(calls).toHaveLength(1);
    calls[0](["ancienne liste"]);
    await vi.waitFor(() => expect(calls).toHaveLength(2));
    calls[1](["nouvelle liste"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["nouvelle liste"]));
  });

  it("connexion à Home Assistant rétablie (redémarrage) : la liste est relue", async () => {
    calls.length = 0;
    const h = host();
    const ctrl = new DevicesController(h as never);
    ctrl.hostConnected();
    ctrl.hostUpdate();
    calls[0](["avant"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["avant"]));
    for (const listener of h.ready) listener();
    expect(calls).toHaveLength(2);
    calls[1](["après"]);
    await vi.waitFor(() => expect(ctrl.devices).toEqual(["après"]));
  });

  it("retiré de la page avant l'arrivée de la liste : la connexion n'est plus écoutée, sauf s'il revient", async () => {
    calls.length = 0;
    const h = host();
    const ctrl = new DevicesController(h as never);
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
