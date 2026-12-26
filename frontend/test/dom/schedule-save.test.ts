// @vitest-environment happy-dom
// Planning : enregistrer une programmation existante, relue juste avant (modifiée ou supprimée
// ailleurs, réponse d'un essai perdue, carte reçue ou changée, annulée puis rouverte).

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import type { SimpleSchedule } from "../../src/views/automations";
import { fr } from "./fake-hass";
import { settle } from "./helpers";
import { byLabel, byText, clean, click, itemLabel, message, MODEL, openList, save, type Section, setup, simple } from "./schedules-helpers";

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const VACATION = { condition: "state", entity_id: "input_boolean.vacances", state: "off" };
const UPSTAIRS = { ...MODEL, floorId: 4, mapId: 4 };

type Configs = Map<string, Record<string, any>>;
/** Éditeur ouvert sur « Matin » (10:00) ; `change` : ce que fait l'autre écran ou l'éditeur de HA. */
const openThen = async (change: (configs: Configs) => void = () => undefined, patch: Partial<SimpleSchedule> = {}) => {
  const ctx = await setup({ autos: [simple("automation.matin", "matin", "Matin", patch)] });
  await openList(ctx.el);
  await click(ctx.el, byLabel(ctx.el, itemLabel("edit", "Matin")));
  change(ctx.configs);
  return ctx;
};
const setTime = async (el: Section, value: string) => {
  const input = el.shadowRoot.querySelector<HTMLInputElement>('input[type="time"]')!;
  input.value = value;
  input.dispatchEvent(new Event("change"));
  await el.updateComplete;
};
const edited = (configs: Configs, patch: Record<string, unknown>) => configs.set("matin", { ...configs.get("matin")!, ...patch });

describe("Planning : programmation modifiée ailleurs pendant qu'elle est ouverte ici", () => {
  it("condition ajoutée dans HA, heure changée ici : les deux sont gardées", async () => {
    const { el, posted } = await openThen((configs) => edited(configs, { conditions: [VACATION], description: "Vue dans HA" }));
    await setTime(el, "11:30");
    await save(el);
    expect(posted).toHaveLength(1);
    expect(posted[0].conditions).toEqual([VACATION]);
    expect(posted[0].description).toBe("Vue dans HA");
    expect(posted[0].triggers).toEqual([{ trigger: "time", at: "11:30:00", weekday: ["mon", "tue", "wed", "thu", "fri"] }]);
    expect(message(el)).toBe(fr("saved_automation"));
    expect(el._draft).toBeUndefined();
  });

  it("heure changée des deux côtés : rien n'est écrit, c'est dit, le brouillon reste ; rouverte, elle est à jour", async () => {
    const { el, posted } = await openThen((configs) => edited(configs, { triggers: [{ trigger: "time", at: "07:30:00", weekday: ["mon"] }] }));
    await setTime(el, "11:30");
    await save(el);
    expect(posted).toHaveLength(0);
    expect(message(el)).toBe(fr("schedule_changed_elsewhere"));
    expect(el._draft!.schedule.time).toBe("11:30");
    expect(el.isDirty()).toBe(true);
    await click(el, byText(el, fr("cancel")));
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    expect(el._draft!.schedule).toMatchObject({ time: "07:30", days: [0] });
  });

  it("devenue illisible pour l'éditeur (action ajoutée dans HA) : rien n'est écrit", async () => {
    const { el, posted } = await openThen((configs) => edited(configs, { actions: [...configs.get("matin")!.actions, { action: "notify.notify", data: { message: "Fini" } }] }));
    await setTime(el, "11:30");
    await save(el);
    expect(posted).toHaveLength(0);
    expect(message(el)).toBe(fr("schedule_changed_elsewhere"));
  });

  it("supprimée ailleurs : recréée seulement si on le demande", async () => {
    const confirm = vi.fn((_text: string) => false);
    vi.stubGlobal("confirm", confirm);
    const { el, posted } = await openThen((configs) => configs.delete("matin"));
    await setTime(el, "11:30");
    await save(el);
    expect(confirm).toHaveBeenCalledWith(fr("schedule_gone_confirm"));
    expect(posted).toHaveLength(0);
    expect(el._draft!.schedule.time).toBe("11:30");
    confirm.mockReturnValue(true);
    await save(el);
    expect(posted).toHaveLength(1);
    expect(posted[0]).toMatchObject({ id: "matin", alias: "Matin", triggers: [{ at: "11:30:00" }] });
  });

  it("relecture impossible (HA qui redémarre) : erreur affichée, rien n'est écrit, brouillon gardé", async () => {
    const { el, posted, callApi } = await openThen(() => undefined);
    await setTime(el, "11:30");
    callApi.mockImplementationOnce(async () => Promise.reject({ error: "Response error: 502", status_code: 502, body: "Bad Gateway" }));
    await save(el);
    expect(posted).toHaveLength(0);
    expect(message(el)).toBe(fr("error_prefix", { error: "Response error: 502" }));
    expect(el._draft).toBeDefined();
  });

  it("plusieurs passages réglés ailleurs, heure changée ici sans carte affichée : les pièces et les passages restent", async () => {
    const { el, posted, configs } = await openThen();
    el.model = undefined;
    await settle(el);
    configs.set("matin", simple("automation.matin", "matin", "Matin", { mode: "all", repeats: 2, rooms: [1, 2], mapId: 3 }).config);
    await setTime(el, "11:30");
    await save(el);
    expect(clean(posted[0])).toMatchObject({ alias: "dc:clean_all", data: { segments: [1, 2], repeats: 2 } });
    expect(posted[0].conditions).toEqual([expect.objectContaining({ alias: "dc:map", value_template: expect.stringContaining("== 3") })]);
  });
});

describe("Planning : pendant la relecture ou l'envoi", () => {
  /** « Enregistrer », puis `meanwhile` avant la réponse de Home Assistant. */
  const saveWhile = async (el: Section, meanwhile: () => unknown) => {
    byText(el, fr("save"))!.click();
    await meanwhile();
    await settle(el);
  };

  it("réponse perdue alors que HA a enregistré : le nouvel essai enregistre, pas « modifiée ailleurs »", async () => {
    const { el, posted, callApi } = await openThen();
    await click(el, byText(el, fr("mode_rooms")));
    await click(el, byText(el, "Cuisine"));
    const answer = callApi.getMockImplementation()!;
    callApi.mockImplementation(async (method, path, data) => {
      const done = await answer(method, path, data);
      if (method === "POST" && posted.length === 1) throw new Error("Connection lost");
      return done;
    });
    await save(el);
    expect(message(el)).toBe(fr("error_prefix", { error: "Connection lost" }));
    await setTime(el, "11:30");
    await save(el);
    expect(message(el)).toBe(fr("saved_automation"));
    expect(posted).toHaveLength(2);
    expect(posted[1].triggers[0].at).toBe("11:30:00");
    expect(clean(posted[1]).data.segments).toEqual([1]);
  });

  it("réponse perdue, puis modifiée ailleurs : toujours dit, rien n'est écrasé", async () => {
    const { el, posted, callApi, configs } = await openThen();
    await setTime(el, "11:30");
    const answer = callApi.getMockImplementation()!;
    callApi.mockImplementation(async (method, path, data) => {
      const done = await answer(method, path, data);
      if (method === "POST") throw new Error("Connection lost");
      return done;
    });
    await save(el);
    edited(configs, { triggers: [{ trigger: "time", at: "07:30:00", weekday: ["mon"] }] });
    await save(el);
    expect(posted).toHaveLength(1);
    expect(message(el)).toBe(fr("schedule_changed_elsewhere"));
  });

  it("annulée pendant la relecture, même rouverte aussitôt : rien n'est écrit, l'éditeur rouvert reste", async () => {
    for (const reopened of [false, true]) {
      const { el, posted, callApi } = await openThen();
      await setTime(el, "11:30");
      const answer = callApi.getMockImplementation()!;
      let release!: () => void;
      const held = new Promise<void>((resolve) => (release = resolve));
      callApi.mockImplementation(async (method, path, data) => (await held, answer(method, path, data)));
      await saveWhile(el, async () => {
        await settle(el);
        await click(el, byText(el, fr("cancel")));
        if (reopened) await click(el, byLabel(el, itemLabel("edit", "Matin")));
        release();
      });
      expect(posted).toHaveLength(0);
      expect(el._draft?.schedule.time).toBe(reopened ? "10:00" : undefined);
      document.body.innerHTML = "";
    }
  });

  it("carte reçue pendant la relecture : enregistrée avec son étage", async () => {
    const { el, posted } = await openThen();
    el.model = undefined;
    await settle(el);
    await setTime(el, "11:30");
    await saveWhile(el, () => (el.model = MODEL));
    expect(posted).toHaveLength(1);
    expect(message(el)).toBe(fr("saved_automation"));
  });

  it("autre étage affiché pendant la relecture : pièces choisies sur l'ancien, rien n'est écrit et c'est dit", async () => {
    const { el, posted } = await openThen();
    await click(el, byText(el, fr("mode_rooms")));
    await click(el, byText(el, "Cuisine"));
    await saveWhile(el, () => (el.model = UPSTAIRS));
    expect(posted).toHaveLength(0);
    expect(message(el)).toBe(fr("error_other_map"));
    expect(el.mapState().selected.size).toBe(0);
  });

  it("« Complet » en plusieurs passages choisi ici, puis autre étage affiché : pas enregistrable (un seul passage partait, sans un mot)", async () => {
    const { el, posted } = await openThen(undefined, { mode: "rooms", rooms: [1], mapId: 3 });
    await click(el, byText(el, fr("mode_all")));
    await click(el, byText(el, "2×"));
    expect(byText(el, fr("save"))!.disabled).toBe(false);
    el.model = UPSTAIRS;
    await settle(el);
    expect(byText(el, fr("save"))!.disabled).toBe(true);
    // Sans carte non plus : la pièce de l'ancien choix n'est pas « toute la maison ».
    el.model = undefined;
    await settle(el);
    expect(byText(el, fr("save"))!.disabled).toBe(true);
    expect(posted).toHaveLength(0);
  });

  it("« Complet » déjà choisi, touché de nouveau, puis autre étage affiché : pièces et passages gardés", async () => {
    const { el, posted } = await openThen(undefined, { mode: "all", repeats: 2, rooms: [1, 2], mapId: 3 });
    await click(el, byText(el, fr("mode_all")));
    expect(el.isDirty()).toBe(false);
    el.model = UPSTAIRS;
    await settle(el);
    await save(el);
    expect(clean(posted[0])).toMatchObject({ alias: "dc:clean_all", data: { segments: [1, 2], repeats: 2 } });
  });

  it("toutes les pièces retirées, puis autre étage affiché : pas enregistrable", async () => {
    const { el } = await openThen(undefined, { mode: "rooms", rooms: [1], mapId: 3 });
    await click(el, byText(el, "Cuisine"));
    el.model = UPSTAIRS;
    await settle(el);
    expect(byText(el, fr("save"))!.disabled).toBe(true);
  });

  it("autre étage affiché : les pièces choisies pour une programmation qui a déjà le sien y restent", async () => {
    const { el, posted } = await openThen(undefined, { mode: "rooms", rooms: [1], mapId: 3 });
    await click(el, byText(el, "Salon"));
    el.model = { ...UPSTAIRS, rooms: [] };
    await settle(el);
    // Le résumé dit ce qui sera enregistré.
    expect(el.shadowRoot.textContent).toContain("#1, #2");
    await saveWhile(el, () => (el.model = UPSTAIRS));
    expect(clean(posted[0]).data.segments).toEqual([1, 2]);
    expect(posted[0].conditions).toEqual([expect.objectContaining({ alias: "dc:map", value_template: expect.stringContaining("== 3") })]);
  });
});
