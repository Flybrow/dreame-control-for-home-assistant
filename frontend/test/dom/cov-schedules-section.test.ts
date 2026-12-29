// @vitest-environment happy-dom
// Planning (<dc-schedules-section>) : liste (bascule, lancement, autre étage, automatisation
// avancée, non-administrateur, liste illisible), éditeur (pièces, zones, aspiration, plusieurs
// passages, zones nommées, programmation d'un autre étage) et enregistrement (configuration écrite,
// rangement refusé). Modifiée ailleurs, essai perdu, carte changée : schedule-save.test.ts.

import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import type { HomeAssistant } from "../../src/ha-types";
import { loadLanguage } from "../../src/i18n";
import type { MapTapDetail } from "../../src/map/map-view";
import type { Shape } from "../../src/map/shapes";
import { buildConfig, newSchedule, notifySchedulesChanged } from "../../src/views/automations";
import { fr } from "./fake-hass";
import { settle } from "./helpers";
import { advanced, buttons, byLabel, byText, clean, click, itemLabel, message, MODEL, newDraft, openList, save, type Section, setup, simple } from "./schedules-helpers";

beforeAll(() => loadLanguage({ language: "fr", locale: { language: "fr" } } as unknown as HomeAssistant));
afterEach(() => {
  document.body.innerHTML = "";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("Planning : liste des programmations", () => {
  it("interrupteur d'une programmation : coupée si elle est active (état réel de HA), puis liste relue", async () => {
    const { el, callService, callWS } = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    // Encadré de la carte Lovelace (styles.ts) : l'en-tête repliable est un enfant direct du bloc.
    expect(el.shadowRoot.querySelector(".block > .fold-title > button.fold")).not.toBeNull();
    await openList(el);
    const reads = callWS.mock.calls.filter(([m]) => m.type === "search/related").length;
    await click(el, el.shadowRoot.querySelector<HTMLButtonElement>('button[role="switch"][aria-label="Matin"]'));
    expect(callService).toHaveBeenCalledWith("automation", "turn_off", { entity_id: "automation.matin" });
    expect(callWS.mock.calls.filter(([m]) => m.type === "search/related").length).toBeGreaterThan(reads);
  });

  it("programmation coupée : l'interrupteur la remet en marche", async () => {
    const { el, callService } = await setup({ autos: [simple("automation.matin", "matin", "Matin", {}, false)] });
    await openList(el);
    await click(el, el.shadowRoot.querySelector<HTMLButtonElement>('button[role="switch"][aria-label="Matin"]'));
    expect(callService).toHaveBeenCalledWith("automation", "turn_on", { entity_id: "automation.matin" });
  });

  it("lancer maintenant : conditions sautées, « lancée » ; avec attente « maison vide », le délai est dit", async () => {
    const { el, callService } = await setup({
      autos: [simple("automation.matin", "matin", "Matin"), simple("automation.attente", "attente", "Attente", { presence: "wait", waitHours: 3 })],
    });
    await openList(el);
    await click(el, byLabel(el, itemLabel("run_now", "Matin")));
    expect(callService).toHaveBeenLastCalledWith("automation", "trigger", { entity_id: "automation.matin", skip_condition: true });
    expect(message(el)).toBe(fr("schedule_started"));
    await click(el, byLabel(el, itemLabel("run_now", "Attente")));
    expect(callService).toHaveBeenLastCalledWith("automation", "trigger", { entity_id: "automation.attente", skip_condition: true });
    expect(message(el)).toBe(fr("schedule_started_wait", { hours: 3 }));
  });

  it("lancer une programmation de pièces d'un autre étage que celui du robot : refusé, expliqué", async () => {
    const { el, callService } = await setup({ autos: [simple("automation.etage", "etage", "Étage", { mode: "rooms", rooms: [5], mapId: 4 })] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("run_now", "Étage")));
    expect(callService).not.toHaveBeenCalled();
    expect(message(el)).toBe(fr("schedule_run_other_map"));
  });

  it("étage du robot inconnu (attribut absent) : celui de la carte affichée sert de repère", async () => {
    const { el, callService } = await setup({ selectedMap: null, autos: [simple("automation.ici", "ici", "Ici", { mode: "rooms", rooms: [1], mapId: 3 })] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("run_now", "Ici")));
    expect(callService).toHaveBeenCalledWith("automation", "trigger", { entity_id: "automation.ici", skip_condition: true });
  });

  it("automatisation avancée : lancement confirmé d'abord (refus : rien), « ouvrir dans HA » au lieu de « modifier »", async () => {
    const confirm = vi.fn((_text: string) => false);
    vi.stubGlobal("confirm", confirm);
    const pushState = vi.spyOn(history, "pushState").mockImplementation(() => undefined);
    const { el, callService } = await setup({ autos: [advanced()] });
    await openList(el);
    expect(byLabel(el, itemLabel("edit", "Avancée"))).toBeNull();
    await click(el, byLabel(el, itemLabel("run_now", "Avancée")));
    expect(confirm).toHaveBeenCalledWith(fr("run_advanced_confirm", { name: "Avancée" }));
    expect(callService).not.toHaveBeenCalled();
    confirm.mockReturnValue(true);
    await click(el, byLabel(el, itemLabel("run_now", "Avancée")));
    expect(callService).toHaveBeenCalledWith("automation", "trigger", { entity_id: "automation.avancee", skip_condition: true });
    await click(el, byLabel(el, itemLabel("open_in_ha", "Avancée")));
    expect(pushState.mock.calls[0][2]).toBe("/config/automation/edit/avancee");
  });

  it("non-administrateur : programmations de HA jamais lues et dites réservées (ni « 0 », ni « aucune programmation »)", async () => {
    const { el, callWS, callApi } = await setup({ admin: false, autos: [simple("automation.matin", "matin", "Matin")] });
    expect(callWS).not.toHaveBeenCalled();
    expect(callApi).not.toHaveBeenCalled();
    expect(el.shadowRoot.querySelector(".block")!.textContent!.replace(/\s+/g, " ").trim()).toBe(`${fr("ha_schedules")} ${fr("admin_only_schedules")}`);
    expect(buttons(el)).toHaveLength(0);
  });

  it("condition changée dans HA après l'enregistrement (attente « maison vide ») : à réenregistrer, dit dans la liste", async () => {
    const auto = simple("automation.matin", "matin", "Matin", { presence: "wait", notToday: true, mode: "rooms", rooms: [1], mapId: 3 }, true);
    const { el, posted } = await setup({ autos: [auto] });
    await openList(el);
    const said = () => el.shadowRoot.querySelector(".item .sub")!.textContent!.includes(fr("schedule_recheck_outdated"));
    expect(said()).toBe(false);
    const conditions = auto.config.conditions as Array<Record<string, unknown>>;
    conditions.find((c) => c.alias === "dc:map")!.value_template = "{{ state_attr('vacuum.robot', 'selected_map_id') | int(-1) == 4 }}";
    notifySchedulesChanged();
    await settle(el);
    expect(said()).toBe(true);
    // Enregistrée de nouveau : la vérification suit.
    el.model = { ...MODEL, floorId: 4, mapId: 4 };
    await settle(el);
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    await save(el);
    expect(JSON.stringify(posted[0].actions)).toContain("int(-1) == 4");
    expect(said()).toBe(false);
  });

  it("liste illisible : erreur affichée, pas de nombre dans le titre", async () => {
    const { el } = await setup({ related: async () => Promise.reject({ message: "refusé" }) });
    expect(message(el)).toBe(fr("error_prefix", { error: "refusé" }));
    const title = el.shadowRoot.querySelector("button.fold")!.textContent!.trim();
    expect(title).toBe(fr("ha_schedules"));
  });

  it("automatisation illisible sur le moment : dit (pas « personnalisée »), puis relue au retour de la liaison", async () => {
    const { el, callApi } = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    await openList(el);
    const said = () => el.shadowRoot.querySelector(".item .sub")!.textContent!.trim();
    const read = callApi.getMockImplementation()!;
    callApi.mockImplementation(async () => Promise.reject({ status_code: 503, body: null }));
    notifySchedulesChanged();
    await settle(el);
    expect(said()).toBe(fr("schedule_unread"));
    callApi.mockImplementation(read);
    for (const connected of [false, true]) {
      el.hass = { ...el.hass, connection: { connected } } as unknown as HomeAssistant;
      await settle(el);
    }
    expect(said()).toContain(fr("mode_all"));
  });

  it("onglet ouvert pendant le démarrage de Home Assistant : liste relue une fois démarré, son erreur retirée", async () => {
    let starting = true;
    const { el } = await setup({
      autos: [simple("automation.matin", "matin", "Matin")],
      related: async () => (starting ? Promise.reject({ code: "unknown_command", message: "Unknown command." }) : { automation: ["automation.matin"] }),
      state: "STARTING",
    });
    expect(message(el)).toBe(fr("error_prefix", { error: "Unknown command." }));
    starting = false;
    el.hass = { ...el.hass, config: { state: "RUNNING" } } as unknown as HomeAssistant;
    await settle(el);
    expect(message(el)).toBeUndefined();
    expect(el.shadowRoot.querySelector("button.fold")!.textContent!.trim()).toBe(`${fr("ha_schedules")} (1)`);
  });

  it("autre message affiché : la relecture de la liste ne l'efface pas", async () => {
    const { el } = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("run_now", "Matin")));
    notifySchedulesChanged();
    await settle(el);
    expect(message(el)).toBe(fr("schedule_started"));
  });

  it("échec d'une ancienne relecture arrivé après une plus récente : ignoré (liste et pas d'erreur)", async () => {
    let fail: (e: unknown) => void = () => undefined;
    let call = 0;
    const { el } = await setup({
      autos: [simple("automation.matin", "matin", "Matin")],
      related: () => (++call === 1 ? new Promise((_, reject) => (fail = reject)) : Promise.resolve({ automation: ["automation.matin"] })),
    });
    notifySchedulesChanged();
    await settle(el);
    fail({ message: "trop tard" });
    await settle(el);
    expect(message(el)).toBeUndefined();
    expect(el.shadowRoot.querySelector("button.fold")!.textContent!.trim()).toBe(`${fr("ha_schedules")} (1)`);
  });

  it("ancienne relecture arrivée après une plus récente : la liste récente reste affichée", async () => {
    let first: (answer: unknown) => void = () => undefined;
    let call = 0;
    const { el } = await setup({
      autos: [simple("automation.matin", "matin", "Matin")],
      related: () => (++call === 1 ? new Promise((resolve) => (first = resolve)) : Promise.resolve({ automation: ["automation.matin"] })),
    });
    notifySchedulesChanged();
    await settle(el);
    first({ automation: [] });
    await settle(el);
    expect(el.shadowRoot.querySelector("button.fold")!.textContent!.trim()).toBe(`${fr("ha_schedules")} (1)`);
  });

  it("autre robot choisi : les programmations de l'ancien ne sont plus proposées pendant la lecture", async () => {
    let call = 0;
    const { el } = await setup({
      autos: [simple("automation.matin", "matin", "Matin")],
      related: () => (++call === 1 ? Promise.resolve({ automation: ["automation.matin"] }) : new Promise(() => undefined)),
    });
    await openList(el);
    expect(byLabel(el, itemLabel("run_now", "Matin"))).not.toBeNull();
    el.device = { ...el.device, entry_id: "e2", device_ids: ["d2"] };
    await settle(el);
    expect(byLabel(el, itemLabel("run_now", "Matin"))).toBeNull();
  });
});

describe("Planning : éditeur", () => {
  it("pièces : touchées sur la carte ou par leurs boutons, montrées sur la carte, enregistrées avec l'étage", async () => {
    const { el, posted } = await setup();
    await newDraft(el);
    await click(el, byText(el, fr("mode_rooms")));
    expect(el.shadowRoot.textContent).toContain(fr("select_rooms"));
    // Toucher hors d'une pièce : rien.
    el.onMapTap({ mm: [0, 0] } as MapTapDetail);
    el.onMapTap({ room: 2, mm: [300, 400] } as MapTapDetail);
    await click(el, byText(el, "Cuisine"));
    expect([...el.mapState().selected].sort()).toEqual([1, 2]);
    expect(el.shadowRoot.textContent).toContain(fr("rooms_selected", { count: 2 }));
    el.onMapTap({ room: 2, mm: [300, 400] } as MapTapDetail);
    await settle(el);
    expect([...el.mapState().selected]).toEqual([1]);
    expect(el.isDirty()).toBe(true);
    await save(el);
    expect(posted).toHaveLength(1);
    expect(clean(posted[0]).data.segments).toEqual([1]);
    expect(posted[0].conditions).toContainEqual(expect.objectContaining({ alias: "dc:map", value_template: expect.stringContaining("== 3") }));
    expect(message(el)).toBe(fr("saved_automation"));
    expect(el._draft).toBeUndefined();
  });

  it("autre étage affiché pendant l'édition : les pièces choisies sont oubliées", async () => {
    const { el } = await setup();
    await newDraft(el);
    await click(el, byText(el, fr("mode_rooms")));
    await click(el, byText(el, "Cuisine"));
    expect(el.mapState().selected.size).toBe(1);
    // Carte en direct renumérotée (nouveau nettoyage), même étage : rien n'est perdu.
    el.model = { ...MODEL, mapId: 18 };
    await settle(el);
    expect(el.mapState().selected.size).toBe(1);
    el.model = { ...MODEL, floorId: 4, mapId: 19 };
    await settle(el);
    expect(el.mapState().selected.size).toBe(0);
  });

  it("zones : ajoutées au centre de la carte (décalées), 5 au plus, déplacées, retirées, enregistrées", async () => {
    const { el, posted } = await setup();
    await newDraft(el);
    await click(el, byText(el, fr("mode_zone")));
    const add = () => byText(el, fr("add_zone"))!;
    // Pas encore de carte : rien n'est ajouté.
    await click(el, add());
    expect(el.mapState().shapes).toHaveLength(0);
    el.mapView = { centerMm: () => [1000, 2000] };
    await settle(el);
    await click(el, add());
    await click(el, add());
    const shapes = el.mapState().shapes;
    expect(shapes.map((s) => s.points)).toEqual([
      [250, 1250, 1750, 2750],
      [550, 950, 2050, 2450],
    ]);
    for (let i = 0; i < 3; i++) await click(el, add());
    expect(el.mapState().shapes).toHaveLength(5);
    expect(add().disabled).toBe(true);
    // Une forme déplacée remplace l'ancienne ; une retirée disparaît.
    const [first, second] = el.mapState().shapes;
    el.onShapeChange({ ...first, points: [2000, 3000, 0, 0] });
    for (const s of el.mapState().shapes.slice(1)) el.onShapeDelete(s);
    await settle(el);
    expect(el.mapState().shapes.map((s) => s.id)).toEqual([first.id]);
    expect(el.mapState().shapes.some((s) => s.id === second.id)).toBe(false);
    await save(el);
    // Rectangle normalisé (coin bas-gauche, coin haut-droit).
    expect(clean(posted[0]).data.zone).toEqual([[0, 0, 2000, 3000]]);
  });

  it("aspiration : « Inchangée » par défaut, puissance choisie enregistrée", async () => {
    const { el, posted } = await setup({ suctions: ["quiet", "strong"] });
    await newDraft(el);
    const row = [...el.shadowRoot.querySelectorAll(".row")].find((r) => r.textContent!.includes(fr("suction")))!;
    expect([...row.querySelectorAll("button")].map((b) => b.textContent!.trim())).toEqual([fr("unchanged"), "quiet", "strong"]);
    await click(el, [...row.querySelectorAll<HTMLButtonElement>("button")].find((b) => b.textContent!.trim() === "strong"));
    await save(el);
    expect(posted[0].actions).toContainEqual(expect.objectContaining({ alias: "dc:suction", data: { option: "strong" } }));
  });

  it("aspiration indisponible (« unavailable » à la place des choix) : pas proposée ; puissance enregistrée visible et gardée", async () => {
    const labels = (el: Section) => [...el.shadowRoot.querySelectorAll(".row-label")].map((l) => l.textContent!.trim());
    const fresh = await setup({ suctions: ["unavailable"] });
    await newDraft(fresh.el);
    expect(labels(fresh.el)).not.toContain(fr("suction"));
    expect(byText(fresh.el, "unavailable")).toBeUndefined();
    document.body.innerHTML = "";
    const targets = { vacuum: "vacuum.robot", suction: "select.robot_suction_level" };
    const auto = { ...simple("automation.matin", "matin", "Matin"), config: buildConfig({ ...newSchedule(), name: "Matin", suction: "turbo" }, targets, "matin", "Robot") };
    const { el, posted } = await setup({ suctions: ["unavailable"], autos: [auto] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    expect(byText(el, "turbo")!.getAttribute("aria-pressed")).toBe("true");
    await save(el);
    expect(posted[0].actions).toContainEqual(expect.objectContaining({ alias: "dc:suction", data: { option: "turbo" } }));
  });

  it("nettoyage complet en plusieurs passages : toutes les pièces de l'étage, dans leur ordre", async () => {
    const { el, posted } = await setup();
    await newDraft(el);
    await click(el, byText(el, "2×"));
    expect(el.shadowRoot.textContent).toContain(fr("passes_all_rooms"));
    await save(el);
    expect(clean(posted[0])).toMatchObject({ alias: "dc:clean_all", data: { segments: [1, 2], repeats: 2 } });
  });

  it("zones nommées : enregistrées par leur nom", async () => {
    const { el, posted } = await setup();
    el.localFloor = { zones: [{ id: "a1b2c3", name: "Canapé", x: 0, y: 0, width: 1000, height: 1000, angle: 0 }] };
    await newDraft(el);
    await click(el, byText(el, fr("mode_named_zones")));
    await click(el, byText(el, "Canapé"));
    await save(el);
    expect(clean(posted[0])).toMatchObject({ action: "dreame_control.vacuum_clean_named_zone", data: { zone: ["Canapé"] } });
  });

  it("annuler : retour à la liste sans rien enregistrer", async () => {
    const { el, callApi } = await setup();
    await newDraft(el);
    await click(el, byText(el, fr("cancel")));
    expect(el._draft).toBeUndefined();
    expect(byText(el, fr("new_schedule"))).toBeTruthy();
    expect(callApi.mock.calls.some(([m]) => m === "POST")).toBe(false);
  });

  it("robot sans aspirateur connu : rien n'est enregistré", async () => {
    const { el, callApi } = await setup({ noVacuum: true });
    await newDraft(el);
    await save(el);
    expect(callApi.mock.calls.some(([m]) => m === "POST")).toBe(false);
    expect(el._draft).toBeDefined();
  });

  it("rangement refusé par HA après l'enregistrement : programmation enregistrée, message gardé", async () => {
    const { el, posted } = await setup({ organiseFails: true });
    await newDraft(el);
    await save(el);
    expect(posted).toHaveLength(1);
    expect(el._draft).toBeUndefined();
    expect(message(el)).toBe(fr("category_not_applied", { error: "étiquettes indisponibles" }));
  });
});

describe("Planning : programmation existante", () => {
  it("d'un autre étage : pièces verrouillées (carte vide, gestes ignorés), étage d'origine gardé à l'enregistrement", async () => {
    const { el, posted } = await setup({ autos: [simple("automation.etage", "etage", "Étage", { mode: "rooms", rooms: [5], mapId: 4 })] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Étage")));
    expect(el.shadowRoot.textContent).toContain(fr("schedule_locked_other_map"));
    // Pas de choix « Que nettoyer », pas de boutons de pièces.
    expect(byText(el, fr("mode_all"))).toBeUndefined();
    expect(el.mapState().selected.size).toBe(0);
    el.onMapTap({ room: 1, mm: [100, 200] } as MapTapDetail);
    const zone: Shape = { id: "z", kind: "rect", style: "zone", points: [0, 0, 1, 1] };
    el.onShapeChange(zone);
    el.onShapeDelete(zone);
    expect(el.isDirty()).toBe(false);
    await save(el);
    expect(clean(posted[0]).data.segments).toEqual([5]);
    expect(posted[0].conditions).toContainEqual(expect.objectContaining({ alias: "dc:map", value_template: expect.stringContaining("== 4") }));
  });

  it("d'un autre étage, puis cet étage affiché : ses pièces et ses zones sont là, modifiables", async () => {
    const upstairs = { ...MODEL, floorId: 4, mapId: 4, rooms: [5, 6].map((id) => ({ ...MODEL.rooms[0], id, name: `Chambre ${id}` })) };
    const { el, posted } = await setup({
      autos: [
        simple("automation.pieces", "pieces", "Pièces", { mode: "rooms", rooms: [5], mapId: 4 }),
        simple("automation.zones", "zones", "Zones", { mode: "zone", zones: [[0, 0, 1000, 1000]], mapId: 4 }),
      ],
    });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Pièces")));
    el.model = upstairs;
    await settle(el);
    expect(el.shadowRoot.textContent).not.toContain(fr("schedule_locked_other_map"));
    expect([...el.mapState().selected]).toEqual([5]);
    expect(el.isDirty()).toBe(false);
    await click(el, byText(el, "Chambre 6"));
    // Aller et retour : verrouillée sur l'autre étage, le choix en cours n'est pas perdu.
    el.model = MODEL;
    await settle(el);
    expect(el.mapState().selected.size).toBe(0);
    el.model = upstairs;
    await settle(el);
    await save(el);
    expect(clean(posted[0]).data.segments).toEqual([5, 6]);
    el.model = MODEL;
    await click(el, byLabel(el, itemLabel("edit", "Zones")));
    el.model = upstairs;
    await settle(el);
    expect(el.mapState().shapes.map((s) => s.points)).toEqual([[0, 0, 1000, 1000]]);
  });

  it("étapes désactivées dans HA : pas annoncées comme actives ; l'éditeur dit que le choix reste sans effet", async () => {
    const targets = { vacuum: "vacuum.robot", suction: "select.robot_suction_level" };
    const config = buildConfig({ ...newSchedule(), name: "Matin", presence: "wait", suction: "strong" }, targets, "matin", "Robot") as Record<string, any>;
    config.actions = config.actions.map((a: Record<string, any>) => (a.alias === "dc:clean" ? a : { ...a, enabled: false }));
    const { el, posted } = await setup({ suctions: ["strong", "turbo"], autos: [{ entity: "automation.matin", id: "matin", name: "Matin", config }] });
    await openList(el);
    expect(el.shadowRoot.querySelector(".item .sub")!.textContent!.trim()).toBe("lun., mar., mer., jeu., ven. · Nettoyage complet");
    // Attente désactivée : la programmation part tout de suite.
    await click(el, byLabel(el, itemLabel("run_now", "Matin")));
    expect(message(el)).toBe(fr("schedule_started"));
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    const said = () => [...el.shadowRoot.querySelectorAll(".hint")].filter((h) => h.textContent === fr("extra_off")).length;
    expect(said()).toBe(2);
    await click(el, byText(el, fr("unchanged")));
    expect(said()).toBe(1);
    // Autre puissance : l'étape reste désactivée dans HA, et c'est dit avant d'enregistrer.
    await click(el, byText(el, "turbo"));
    expect(said()).toBe(2);
    await save(el);
    expect(posted[0].actions).toContainEqual(expect.objectContaining({ alias: "dc:suction", data: { option: "turbo" }, enabled: false }));
  });

  it("zones enregistrées : remises sur la carte à l'ouverture", async () => {
    const { el } = await setup({ autos: [simple("automation.zones", "zones", "Zones", { mode: "zone", zones: [[0, 0, 1000, 1000]], mapId: 3 })] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Zones")));
    expect(el.mapState().shapes.map((s) => s.points)).toEqual([[0, 0, 1000, 1000]]);
  });

  it("sans heure fixe, nom par défaut (« Robot · Quand tout le monde part ») : champ vide, il suivra le déclencheur", async () => {
    const away = fr("trigger_kind_away");
    const auto = simple("automation.depart", "depart", `Robot · ${away}`, {
      timeEnabled: false,
      triggers: [{ kind: "away", minutes: 10 }],
      conditions: [{ kind: "time", after: "08:00", before: "20:00" }],
    });
    const { el } = await setup({ autos: [auto] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", `Robot · ${away}`)));
    expect(el.shadowRoot.querySelector<HTMLInputElement>('input[type="text"]')!.value).toBe("");
    // Déclencheur et condition repris (copies modifiables).
    expect(el._draft!.schedule.triggers).toEqual([{ kind: "away", minutes: 10 }]);
    expect(el._draft!.schedule.conditions).toEqual([{ kind: "time", after: "08:00", before: "20:00" }]);
  });

  it("nom par défaut de son heure (« Robot 10:00 ») : champ vide, il suivra l'heure", async () => {
    const { el } = await setup({ autos: [simple("automation.dix", "dix", "Robot 10:00")] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Robot 10:00")));
    expect(el.shadowRoot.querySelector<HTMLInputElement>('input[type="text"]')!.value).toBe("");
    // Nom choisi par l'utilisateur : gardé.
    document.body.innerHTML = "";
    const named = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    await openList(named.el);
    await click(named.el, byLabel(named.el, itemLabel("edit", "Matin")));
    expect(named.el.shadowRoot.querySelector<HTMLInputElement>('input[type="text"]')!.value).toBe("Matin");
  });

  it("« Ouvrir dans HA » depuis l'éditeur : l'éditeur d'automatisations de HA s'ouvre sur elle", async () => {
    const pushState = vi.spyOn(history, "pushState").mockImplementation(() => undefined);
    const { el } = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    await click(el, buttons(el).find((b) => b.classList.contains("btn") && b.textContent!.trim() === fr("open_in_ha")));
    expect(pushState.mock.calls[0][2]).toBe("/config/automation/edit/matin");
  });

  it("« Ouvrir dans HA » avec des modifications en cours : confirmation d'abord (refus : on reste)", async () => {
    const pushState = vi.spyOn(history, "pushState").mockImplementation(() => undefined);
    const confirm = vi.fn((_text: string) => false);
    vi.stubGlobal("confirm", confirm);
    const { el } = await setup({ autos: [simple("automation.matin", "matin", "Matin")] });
    await openList(el);
    await click(el, byLabel(el, itemLabel("edit", "Matin")));
    const name = el.shadowRoot.querySelector<HTMLInputElement>('input[type="text"]')!;
    name.value = "Matin modifié";
    name.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    await el.updateComplete;
    const open = () => buttons(el).find((b) => b.classList.contains("btn") && b.textContent!.trim() === fr("open_in_ha"));
    await click(el, open());
    expect(confirm).toHaveBeenCalledWith(fr("unsaved_confirm"));
    expect(pushState).not.toHaveBeenCalled();
    confirm.mockReturnValue(true);
    await click(el, open());
    expect(pushState.mock.calls[0][2]).toBe("/config/automation/edit/matin");
  });
});

describe("Planning : « Annuler » pendant l'envoi, puis une autre programmation ouverte", () => {
  for (const [name, label] of [
    ["enregistrement", "save"],
    ["« Plus de réglages »", "more_settings"],
    ["suppression", "delete"],
  ] as const) {
    it(`${name} : à la réponse, l'autre reste ouverte avec ses modifications`, async () => {
      vi.stubGlobal("confirm", () => true);
      const pushState = vi.spyOn(history, "pushState").mockImplementation(() => undefined);
      const { el, callApi } = await setup({ autos: [simple("automation.matin", "matin", "Matin"), simple("automation.soir", "soir", "Soir")] });
      const answer = callApi.getMockImplementation()!;
      let release!: () => void;
      callApi.mockImplementation(async (method, path, data) => {
        if (method !== "GET") await new Promise<void>((resolve) => (release = resolve));
        return answer(method, path, data);
      });
      await openList(el);
      await click(el, byLabel(el, itemLabel("edit", "Matin")));
      await click(el, byText(el, fr(label)));
      await click(el, byText(el, fr("cancel")));
      await click(el, byLabel(el, itemLabel("edit", "Soir")));
      const input = el.shadowRoot.querySelector<HTMLInputElement>('input[type="time"]')!;
      input.value = "20:30";
      input.dispatchEvent(new Event("change"));
      release();
      await settle(el);
      expect(callApi.mock.calls.filter(([method]) => method !== "GET")).toHaveLength(1);
      expect(el._draft?.schedule).toMatchObject({ name: "Soir", time: "20:30" });
      expect(el.isDirty()).toBe(true);
      expect(pushState).not.toHaveBeenCalled();
    });
  }
});
