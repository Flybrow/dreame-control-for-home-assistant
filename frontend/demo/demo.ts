// Page de démonstration : faux Home Assistant + logement fictif.
// Sert aux captures du README (aucune donnée réelle) : demo/index.html?dark=1&narrow=1

import "../src/index";
import type { HassEntity, HomeAssistant } from "../src/ha-types";
import { buildConfig, newSchedule, type SimpleSchedule } from "../src/views/automations";
import { fakeMap, localZones, PLAN_SIZE, ROOMS, roomName, roomNamesIn } from "./fake-map";
import { fakeStatistics } from "./fake-stats";

const params = new URLSearchParams(location.search);
const dark = params.get("dark") !== "0";
const lang = params.get("lang") ?? "fr";
/** Texte du logement fictif : français, sinon anglais (captures du README anglais). */
const tr = (fr: string, en: string): string => (lang === "fr" ? fr : en);
const roomNames = roomNamesIn(lang);
const tab = Number(params.get("tab") ?? 0);
const selectRooms = params.get("rooms");

const ent = (entity_id: string, state: string, attributes: Record<string, unknown> = {}): HassEntity => ({
  entity_id,
  state,
  attributes: { friendly_name: `Robot ${attributes.name ?? entity_id.split(".")[1].replace("robot_", "").replace(/_/g, " ")}`, ...attributes },
});

const LABELS: Record<string, string> = {
  cleaning: tr("Nettoyage", "Cleaning"),
  quiet: tr("Silencieuse", "Quiet"),
  standard: tr("Classique", "Standard"),
  strong: tr("Forte", "Strong"),
  turbo: "Turbo",
  armed_away: tr("Armée (absence)", "Armed away"),
  disarmed: tr("Désarmée", "Disarmed"),
  brush: tr("Brosse principale emmêlée", "Main brush tangled"),
  "1x": tr("Après chaque tâche", "After every task"),
  "2x": tr("Après deux nettoyages", "After two cleanings"),
  "3x": tr("Après trois nettoyages", "After three cleanings"),
};

// Nettoyages des derniers jours, dont deux départs annulés tout de suite (0 min, 0 m²).
const NOW_S = Date.now() / 1000;
const HISTORY_ROWS: Array<[number, number, number, string, boolean]> = [
    [0, 40, 58, "Room cleaning", true],
    [0.15, 0, 0, "Cleaning", false],
    [1, 41, 59, "Cleaning", false],
    [2, 42, 60, "Cleaning", true],
    [2.1, 0, 0, "Room cleaning", false],
    [3, 43, 61, "Room cleaning", true],
    [4, 44, 62, "Cleaning", true],
    [5, 45, 63, "Cleaning", true],
];
const history = Object.fromEntries(
  HISTORY_ROWS.map(([d, time, area, status, completed], i) => [
    `entry ${i}`,
    {
      timestamp: NOW_S - d * 86400,
      cleaning_time: `${time} min`,
      cleaned_area: `${area} m²`,
      status,
      completed,
      // Modèles récents : pièce non atteinte (porte fermée) et mode de nettoyage.
      ...(i === 2 ? { blocked_rooms: { "4": "Blocked by door" } } : {}),
      ...(i === 0 ? { cleanup_method: "Customized cleaning" } : {}),
    },
  ]),
);

// Journal de bord de HA (qui a lancé, arrêté ; erreurs) pour les trois nettoyages les plus récents.
const at = (row: number, after = 0) => NOW_S - HISTORY_ROWS[row][0] * 86400 + after;
const byAlex = { context_user_id: "demo-alex", context_domain: "vacuum", context_event_type: "call_service" };
const morning = { context_event_type: "automation_triggered", context_domain: "automation", context_name: tr("Ménage du matin", "Morning clean") };
const logbook = [
  { when: at(0, 2), state: "cleaning", entity_id: "vacuum.robot", ...byAlex, context_domain: "script", context_service: "robot_kitchen" },
  { when: at(0, 2400), state: "returning", entity_id: "vacuum.robot" },
  { when: at(1, 3), state: "cleaning", entity_id: "vacuum.robot", ...morning },
  { when: at(1, 20), state: "returning", entity_id: "vacuum.robot", ...byAlex, context_service: "return_to_base" },
  { when: at(2, 2), state: "cleaning", entity_id: "vacuum.robot", ...morning },
  { when: at(2, 900), state: "error", entity_id: "vacuum.robot" },
  { when: at(2, 900), state: "brush", entity_id: "sensor.robot_error" },
  { when: at(2, 1500), state: "returning", entity_id: "vacuum.robot" },
];

// Programmations de Home Assistant actives (onglet Planning).
const weekdays: SimpleSchedule = { ...newSchedule(), name: tr("Semaine", "Weekdays"), presence: "wait" };
const kitchen: SimpleSchedule = {
  ...newSchedule(),
  name: tr("Cuisine après le dîner", "Kitchen after dinner"),
  time: "21:30",
  days: [0, 1, 2, 3, 4, 5, 6],
  mode: "rooms",
  rooms: [2],
  repeats: 2,
  suction: "strong",
};
/** Programmation active du robot : du lundi au vendredi, comme « Semaine ». */
const ROBOT_TIME = "09:30";

/** Premier départ de ces trois programmations (capteur « Prochain nettoyage », calculé par l'intégration). */
const next = [weekdays, kitchen, { name: undefined, time: ROBOT_TIME, days: weekdays.days }]
  .map(({ name, time, days }) => {
    const [hours, minutes] = time.split(":").map(Number);
    const start = new Date();
    start.setHours(hours, minutes, 0, 0);
    while (start.getTime() <= Date.now() || !days.includes((start.getDay() + 6) % 7)) start.setDate(start.getDate() + 1);
    return { name, start };
  })
  .sort((a, b) => a.start.getTime() - b.start.getTime())[0];

const states: Record<string, HassEntity> = Object.fromEntries(
  [
    ent("vacuum.robot", "cleaning", {
      name: "",
      battery: 76,
      cleaned_area: 18,
      cleaning_time: 14,
      rooms: { [tr("Carte 1", "Map 1")]: ROOMS.map((r) => ({ id: r.id, name: roomName(r, lang) })) },
      water_volume: "medium",
      ap: { ssid: tr("Maison", "Home"), ip: "192.168.1.42", rssi: -54 },
      timezone: "Europe/Paris",
      voice_packet_id: tr("FR", "EN"),
      // Programmations enregistrées dans le robot (format de l'attribut amont).
      schedule: [
        { id: 1, enabled: true, invalid: false, time: ROBOT_TIME, repeats: "0111110", once: false, map_id: "0", suction_level: 1, water_volume: 2, options: null },
        { id: 2, enabled: false, invalid: false, time: "11:00", repeats: "0000001", once: false, map_id: "1", suction_level: 2, water_volume: 2, options: ["2", "4"] },
      ],
    }),
    ent("select.robot_suction_level", "standard", { options: ["quiet", "standard", "strong", "turbo"], name: tr("Aspiration", "Suction") }),
    ent("select.robot_auto_empty_frequency", "1x", { options: ["1x", "2x", "3x"], name: tr("Fréquence de vidage automatique", "Auto-empty frequency") }),
    ent("switch.robot_dnd", "on", { name: tr("Ne pas déranger", "Do not disturb") }),
    ent("time.robot_dnd_start", "22:00:00", { name: tr("Début ne pas déranger", "Do not disturb start") }),
    ent("time.robot_dnd_end", "08:00:00", { name: tr("Fin ne pas déranger", "Do not disturb end") }),
    ent("switch.robot_auto_dust_collecting", "on", { name: tr("Vidage automatique", "Auto-empty") }),
    ent("switch.robot_carpet_boost", "on", { name: tr("Booster tapis", "Carpet boost") }),
    ent("switch.robot_child_lock", "off", { name: tr("Verrouillage enfant", "Child lock") }),
    ent("switch.robot_cleaning_sequence", "off", { name: tr("Ordre de nettoyage", "Cleaning sequence") }),
    ent("number.robot_volume", "60", { min: 0, max: 100, step: 1, unit_of_measurement: "%", name: "Volume" }),
    ent("sensor.robot_main_brush_left", "82", { unit_of_measurement: "%", name: tr("Brosse principale", "Main brush") }),
    ent("sensor.robot_main_brush_time_left", "246", { unit_of_measurement: "h", name: tr("Temps restant brosse principale", "Main brush time left") }),
    ent("sensor.robot_side_brush_left", "41", { unit_of_measurement: "%", name: tr("Brosse latérale", "Side brush") }),
    ent("sensor.robot_side_brush_time_left", "82", { unit_of_measurement: "h", name: tr("Temps restant brosse latérale", "Side brush time left") }),
    ent("sensor.robot_filter_left", "9", { unit_of_measurement: "%", name: tr("Filtre", "Filter") }),
    ent("sensor.robot_filter_time_left", "14", { unit_of_measurement: "h", name: tr("Temps restant filtre", "Filter time left") }),
    // Totaux supérieurs à ceux du graphique d'activité sur douze mois (fake-stats.ts).
    ent("sensor.robot_total_cleaned_area", "8943", { name: tr("Surface totale", "Total area") }),
    ent("sensor.robot_total_cleaning_time", "10840", { name: tr("Durée totale", "Total time") }),
    ent("sensor.robot_cleaning_count", "271", { name: tr("Nettoyages", "Cleanings") }),
    ent("sensor.robot_first_cleaning_date", "2025-10-18T08:00:00+00:00", { name: tr("Premier nettoyage", "First cleaning") }),
    ent("sensor.robot_cleaning_history", "", { ...history, name: tr("Historique", "History") }),
    ent("sensor.robot_next_cleaning", next.start.toISOString(), { name: tr("Prochain nettoyage", "Next cleaning"), schedule: next.name }),
    ent("sensor.robot_error", "no_error", { name: tr("Erreur", "Error") }),
    ent("person.alex", "home", { friendly_name: "Alex", user_id: "demo-alex" }),
    ent("script.robot_kitchen", "off", { friendly_name: tr("Aspirer la cuisine", "Vacuum the kitchen") }),
    ent("button.robot_reset_main_brush", "unknown", { name: tr("Réinitialiser brosse principale", "Reset main brush") }),
    ent("button.robot_reset_side_brush", "unknown", { name: tr("Réinitialiser brosse latérale", "Reset side brush") }),
    ent("button.robot_reset_filter", "unknown", { name: tr("Réinitialiser filtre", "Reset filter") }),
  ].map((e) => [e.entity_id, e]),
);

// ?native=fichier.json : image native {image, calibration, map_id} et caméra de carte
// (essai local de la carte native avec une vraie image, jamais publiée).
const nativeFile = params.get("native");
const nativeEvent: unknown = nativeFile ? await (await fetch(nativeFile)).json() : undefined;
if (nativeEvent) states["camera.robot_map_map"] = ent("camera.robot_map_map", "idle", {});

const entities: Record<string, Record<string, string>> = {};
for (const id of Object.keys(states)) {
  const [platform, object] = id.split(".");
  const key = platform === "vacuum" ? "dreame_control" : object.replace(/^robot_/, "");
  (entities[platform] ??= {})[key] = id;
}
// Entité de la maison (pas du robot) : déclencheur d'exemple du Planning.
states["alarm_control_panel.maison"] = { ...ent("alarm_control_panel.maison", "disarmed"), attributes: { friendly_name: tr("Alarme", "Alarm") } };

const device = { entry_id: "demo", name: "Robot", model: "dreame.vacuum.demo", firmware: "4.3.9_1453", entities, device_ids: ["demo-device"] };

// Automatisations d'exemple : trois générées par le Planning, une personnalisée.
const targets = { vacuum: "vacuum.robot", suction: "select.robot_suction_level", history: "sensor.robot_cleaning_history" };
const automations: Record<string, Record<string, unknown>> = {
  "automation.robot_semaine": buildConfig(weekdays, targets, "a", ""),
  "automation.robot_cuisine": buildConfig(kitchen, targets, "b", ""),
  // Avec « Plus de déclencheurs » et « Plus de conditions ».
  "automation.robot_week_end": buildConfig(
    {
      ...newSchedule(),
      name: tr("Week-end", "Weekend"),
      time: "14:00",
      days: [5],
      mode: "rooms",
      rooms: [4, 5],
      notToday: true,
      triggers: [{ kind: "state", entity: "alarm_control_panel.maison", to: "armed_away", minutes: 5 }],
      conditions: [{ kind: "time", after: "09:00", before: "19:00" }],
    },
    targets, "c", "",
  ),
  "automation.robot_depart": { id: "d", alias: tr("Nettoyer au départ de tout le monde", "Clean when everyone leaves"), triggers: [{ trigger: "state", entity_id: "zone.home", to: "0" }], actions: [{ action: "vacuum.start" }] },
};
for (const [entityId, config] of Object.entries(automations)) {
  states[entityId] = ent(entityId, entityId === "automation.robot_week_end" ? "off" : "on", { name: config.alias, id: config.id });
  states[entityId].attributes.friendly_name = String(config.alias);
}

// ?local=1 : robot sans meubles, avec image de fond et zones de nettoyage nommées (captures).
const localDemo = params.get("local") === "1";
const localFloors: Record<string, Record<string, unknown>> = localDemo
  ? {
      "1": {
        background: { image_id: "d".repeat(32), ...PLAN_SIZE, x: 0, y: 0, scale: 10, angle: 0, opacity: 0.5 },
        zones: localZones(lang === "fr"),
      },
    }
  : {};
const localListeners = new Set<(ev: unknown) => void>();
const localChanged = () => localListeners.forEach((cb) => cb({ floors: { ...localFloors } }));
const setLocal = (floor: unknown, key: string, value: unknown) => {
  const content = { ...(localFloors[String(floor)] ?? {}) };
  if (value && (!Array.isArray(value) || value.length)) content[key] = value;
  else delete content[key];
  localFloors[String(floor)] = content;
  localChanged();
};

/** Réglages Dreame Control (notifications, seuil d'usure…), gardés le temps de la visite. */
let settings: Record<string, unknown> = {
  notify_targets: ["mobile_app_alex"],
  notify_finished: true,
  notify_error: true,
  notify_consumable: false,
  todo_entity: null,
  consumable_threshold: 10,
};

const hass: HomeAssistant = {
  states,
  // Démo : toutes les fonctions (administrateur).
  user: { is_admin: true, name: "Demo" },
  language: lang,
  locale: { language: lang },
  config: { state: "RUNNING" },
  themes: { darkMode: dark },
  connection: {
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    subscribeMessage: async <T,>(cb: (msg: T) => void, msg?: { type?: string }) => {
      if (msg?.type === "dreame_control/local_map/subscribe") {
        const send = cb as (ev: unknown) => void;
        localListeners.add(send);
        send({ floors: { ...localFloors } });
        return async () => void localListeners.delete(send);
      }
      if (msg?.type === "dreame_control/map/native/subscribe") {
        if (!nativeEvent) throw new Error("no map camera");
        cb(nativeEvent as T);
        return async () => undefined;
      }
      // ?loading=1 : carte qui n'arrive jamais (capture du chargement).
      if (params.get("loading") === "1") return async () => undefined;
      // ?map=fichier.json : carte enregistrée (essai local d'une vraie carte, jamais publiée).
      const file = params.get("map");
      if (file) {
        cb((await (await fetch(file)).json()) as T);
        return async () => undefined;
      }
      let step = 0;
      cb({ map: fakeMap(true, step, !localDemo), names: roomNames } as T);
      if (params.get("static") === "1") return async () => undefined;
      const timer = setInterval(() => cb({ map: fakeMap(true, ++step % 8, !localDemo), names: roomNames } as T), 3000);
      return async () => clearInterval(timer);
    },
  },
  callWS: async <T,>(msg: Record<string, unknown>): Promise<T> => {
    switch (msg.type) {
      case "dreame_control/devices": {
        const robot = { ...device, wear_threshold: settings.consumable_threshold };
        // ?robots=2 : deux robots (sélecteurs).
        return (params.get("robots") === "2" ? [robot, { ...robot, entry_id: "demo2", name: tr("Robot étage", "Upstairs robot") }] : [robot]) as T;
      }
      case "search/related":
        return { automation: Object.keys(automations) } as T;
      case "automation/config":
        return { config: automations[msg.entity_id as string] } as T;
      case "dreame_control/history/list":
        return [] as T;
      case "logbook/get_events":
        return logbook as T;
      case "logbook/get_action_calls":
        return [] as T;
      case "dreame_control/map/history":
        return { map: fakeMap(true, 20), names: roomNames } as T;
      case "dreame_control/maps/list":
        return { maps: [{ map_id: 1, map_index: 1, custom_name: tr("Rez-de-chaussée", "Ground floor"), selected: true, recovery: [] }], multi_map: false, can_recover: true, running: false } as T;
      case "dreame_control/settings/get":
        return { settings, notify_services: ["mobile_app_alex"], todo_entities: [] } as T;
      case "dreame_control/settings/set":
        settings = { ...settings, ...(msg.settings as Record<string, unknown>) };
        return settings as T;
      case "dreame_control/migration/plan":
        return { available: false } as T;
      case "recorder/statistics_during_period":
        return fakeStatistics(msg.statistic_ids as string[], msg.period) as T;
      case "dreame_control/local_map/background":
        setLocal(msg.floor, "background", msg.background);
        return null as T;
      case "dreame_control/local_map/zones":
        setLocal(msg.floor, "zones", msg.zones);
        return null as T;
      case "dreame_control/robot_schedule/save": {
        const vacuum = states["vacuum.robot"];
        const list = (vacuum.attributes.schedule as Record<string, unknown>[]).slice();
        const t = msg.task as Record<string, unknown> & { rooms: number[] };
        const id = (t.id as number | undefined) ?? Math.max(0, ...list.map((x) => Number(x.id))) + 1;
        const entry = { id, enabled: t.enabled, invalid: false, time: t.time, repeats: t.days, once: t.once, map_id: String(t.map_id), suction_level: t.suction, water_volume: t.water, options: t.rooms.length ? t.rooms.map(String) : null };
        const i = list.findIndex((x) => x.id === id);
        if (i < 0) list.push(entry);
        else list[i] = entry;
        states["vacuum.robot"] = { ...vacuum, attributes: { ...vacuum.attributes, schedule: list } };
        return { id } as T;
      }
      case "dreame_control/robot_schedule/toggle": {
        const vacuum = states["vacuum.robot"];
        const list = (vacuum.attributes.schedule as Record<string, unknown>[]).map((x) => (x.id === msg.schedule_id ? { ...x, enabled: msg.enabled } : x));
        states["vacuum.robot"] = { ...vacuum, attributes: { ...vacuum.attributes, schedule: list } };
        return null as T;
      }
      case "dreame_control/robot_schedule/delete": {
        const vacuum = states["vacuum.robot"];
        const list = (vacuum.attributes.schedule as Record<string, unknown>[]).filter((x) => x.id !== msg.schedule_id);
        states["vacuum.robot"] = { ...vacuum, attributes: { ...vacuum.attributes, schedule: list } };
        return null as T;
      }
      default:
        return undefined as T;
    }
  },
  // Envoi d'image (image_upload de HA) : la démo sert toujours son plan (harness.mjs).
  fetchWithAuth: async () => new Response(JSON.stringify({ id: "e".repeat(32) }), { status: 200 }),
  callService: async () => undefined,
  // Lecture REST du fichier des automatisations (chemin administrateur de l'interface).
  callApi: async <T,>(_method: string, path: string) => {
    const id = decodeURIComponent(path.replace(/^config\/automation\/config\//, ""));
    return Object.values(automations).find((c) => c.id === id) as T;
  },
  formatEntityState: (obj, state) => LABELS[state ?? obj.state] ?? state ?? obj.state,
  formatEntityAttributeValue: (_obj, attribute, value) =>
    attribute === "description" && value === "brush"
      ? tr("Brosse principale emmêlée. Retirez la brosse et coupez les cheveux enroulés.", "Main brush tangled. Remove the brush and cut the wrapped hair.")
      : String(value),
};

document.body.classList.toggle("dark", dark);
// Champs et barres de défilement du navigateur : clairs ou sombres comme le thème, ce que fait Home Assistant.
document.querySelector<HTMLMetaElement>('meta[name="color-scheme"]')!.content = dark ? "dark" : "light";
// <ha-card> de HA, réduit à son apparence (fond, coins, ombre) : la carte et la tuile de la démo.
if (!customElements.get("ha-card")) {
  customElements.define(
    "ha-card",
    class extends HTMLElement {
      constructor() {
        super();
        this.attachShadow({ mode: "open" }).innerHTML =
          "<style>:host{display:block;background:var(--card-background-color);color:var(--primary-text-color);border-radius:12px;box-shadow:0 1px 3px rgba(0,0,0,.2)}</style><slot></slot>";
      }
    },
  );
}
if (params.get("card") === "1" || params.get("tile") === "1") {
  // ?card=1 : la carte Lovelace complète ; ?tile=1 : la tuile (au lieu du panneau).
  const tag = params.get("tile") === "1" ? "dreame-control-tile-card" : "dreame-control-card";
  const card = document.createElement(tag) as HTMLElement & { hass: HomeAssistant; setConfig(c: object): void };
  card.setConfig({ type: `custom:${tag}`, variant: "full" });
  card.hass = hass;
  card.style.cssText = "display:block;max-width:520px;margin:16px";
  document.body.append(card);
} else {
  const panel = document.createElement("dreame-control-panel") as HTMLElement & { hass: HomeAssistant; narrow: boolean };
  panel.hass = hass;
  panel.narrow = params.get("narrow") === "1";
  document.body.append(panel);
}

/** Éléments trouvés dans toute l'interface, « shadow roots » compris. */
const deepAll = (selector: string, root: ParentNode = document): HTMLElement[] => {
  const found = [...root.querySelectorAll<HTMLElement>(selector)];
  for (const el of root.querySelectorAll("*")) if (el.shadowRoot) found.push(...deepAll(selector, el.shadowRoot));
  return found;
};
const deep = (selector: string): HTMLElement | undefined => deepAll(selector)[0];
// Servent aussi aux scripts de capture (harness.mjs, header/).
Object.assign(window, { deep, deepAll });

// Mise en situation : onglet et sélection voulus pour la capture.
setTimeout(() => {
  // Onglets repérés par leur rôle : la page (page-tabs) et la carte (tabs) n'ont pas la même classe.
  if (tab) deep(`[role="tablist"] [role="tab"]:nth-child(${tab + 1})`)?.click();
  setTimeout(() => {
    const tool = params.get("tool");
    if (tool) deep("dc-editor-section")?.shadowRoot?.querySelector<HTMLElement>(`.segmented button:nth-child(${tool})`)?.click();
    if (selectRooms) {
      deep(".segmented button:nth-child(2)")?.click();
      const view = deep("dc-clean-section") as unknown as { onMapTap(d: { room: number; mm: number[] }): void };
      for (const id of selectRooms.split(",")) view?.onMapTap({ room: Number(id), mm: [0, 0] });
    }
  }, 300);
}, 800);
