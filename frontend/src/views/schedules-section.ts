// <dc-schedules-section> : programmations = automatisations Home Assistant.
// Liste de toutes les automatisations du robot ; éditeur simple pour celles
// qui suivent le modèle Dreame Control, éditeur HA pour les autres.
// En dessous, celles enregistrées dans le robot (<dc-robot-schedules>).
// Résumés : schedule-summary.ts ; blocs de l'éditeur : schedule-editor-blocks.ts et
// schedule-editor-parts.ts.

import { html, nothing } from "lit";
import { property, query, state } from "lit/decorators.js";
import { customElement } from "../custom-element";
import { type DeviceInfo, isAdmin, isRunning, vacuumEntityOf } from "../api";
import { icon, mdiDelete, mdiFan, mdiOpenInNew, mdiPencil, mdiPlayCircleOutline, mdiPlus, mdiRepeat } from "../icons";
import type { MapTapDetail } from "../map/map-view";
import { zonesOf } from "../map/local-map";
import { allRoomsOf } from "../map/room-order";
import { newShapeId, normalized, rectAround, type Shape } from "../map/shapes";
import {
  allRoomsPasses,
  usesMap,
  buildConfig,
  defaultScheduleName,
  deleteAutomation,
  editableName,
  isOff,
  scheduleRobotName,
  listRobotAutomations,
  mergeConfig,
  isValidTime,
  newAutomationId,
  newSchedule,
  notifySchedulesChanged,
  SCHEDULES_CHANGED,
  openInHa,
  ORGANISE_ENTITY_NOT_FOUND,
  parseConfig,
  parseEditable,
  readAutomationFile,
  recheckOutdated,
  saveAutomation,
  knownFloorsOf,
  scheduleFloor,
  targetsOf,
  type ForeignParts,
  type RobotAutomation,
  type SimpleSchedule,
} from "./automations";
import { DEFAULT_ZONE_SIZE, MAX_ZONES } from "./clean-section";
import { choicesOf } from "./clean-settings";

import { EMPTY_SELECTION, SectionBase, type MapState } from "./section";
import { type Message, renderChoice, renderFoldBody, renderFoldHeader, renderMessage, renderRepeats, renderRoomButtons, renderSwitch } from "./widgets";
import type { StringKey } from "../i18n";
import "./robot-schedules-block";
import { renderNamedZonePicker, renderOff, renderScheduleSettings, type ScheduleEditorCtx } from "./schedule-editor-parts";
import { awayOnCustomPresence, renderConditionsBlock, renderWhenBlock } from "./schedule-editor-blocks";
import { advancedSummary, foreignSummary, scheduleSummary, type SummaryCtx } from "./schedule-summary";
import { schedulesStyles } from "./schedules-section.styles";
import { mergeSchedules, same } from "./schedule-merge";
import { conditionValid, triggerValid } from "./schedule-rules";
import type { DcRobotSchedules } from "./robot-schedules-block";

const EMPTY_SHAPES: Shape[] = [];

/** Heures valides et toutes différentes (la même deux fois déclencherait deux fois). */
const fullTime = (t: string) => (t.length === 5 ? `${t}:00` : t);
const timesValid = (times: string[]) => times.every(isValidTime) && new Set(times.map(fullTime)).size === times.length;

interface Draft {
  schedule: SimpleSchedule;
  /**
   * Identifiant fixé à l'ouverture : un nouvel essai après une réponse perdue réécrit la
   * même automatisation au lieu d'en créer une seconde.
   */
  id: string;
  /** Automatisation modifiée (absente pour une nouvelle). */
  source?: RobotAutomation;
  /** Déclencheurs et conditions ajoutés dans HA : affichés, gardés tels quels à l'enregistrement. */
  foreign?: ForeignParts;
  /** Repère de cette ouverture : la même programmation, annulée puis rouverte, en a un autre. */
  opening: object;
  /** Dernière version envoyée d'ici : Home Assistant l'a peut-être, même si sa réponse s'est perdue. */
  sent?: Record<string, any>;
}

@customElement("dc-schedules-section")
export class DcSchedulesSection extends SectionBase {
  @state() private _items?: RobotAutomation[];
  @state() private _draft?: Draft;
  @state() private _zones: Shape[] = EMPTY_SHAPES;
  @state() private _rooms: ReadonlySet<number> = EMPTY_SELECTION;
  /** Carte sur laquelle les pièces / zones du brouillon ont été choisies. */
  private _mapId?: number;
  /** Réglages du robot dépliés à l'ouverture de la programmation. */
  private _settingsOpen = false;
  /** Une programmation du robot est ouverte : la carte et la place lui reviennent. */
  @state() private _robotEditing = false;
  /** Liste des programmations Home Assistant dépliée (repliée à chaque ouverture de l'onglet). */
  @state() private _listOpen = false;

  /** Programmations modifiées ailleurs (Agenda, autre onglet) : liste relue. */
  private _onSchedulesChanged = () => {
    if (this.hass && this.device) this._reload();
  };

  connectedCallback(): void {
    super.connectedCallback();
    this._listOpen = false;
    // Retour de l'éditeur de HA (même élément remis en place) : la liste est relue, sinon une
    // version périmée, enregistrée de nouveau, effacerait ce qui vient d'être ajouté dans HA.
    this._loadedFor = undefined;
    this.requestUpdate();
    window.addEventListener(SCHEDULES_CHANGED, this._onSchedulesChanged);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener(SCHEDULES_CHANGED, this._onSchedulesChanged);
  }
  @query("dc-robot-schedules") private _robot?: DcRobotSchedules;
  /** Présentation en cartes (attribut posé par la vue) : suivie pour le bloc du robot. */
  @property({ type: Boolean, attribute: "console" }) consoleLook = false;

  protected willUpdate(changed: Map<string, unknown>): void {
    super.willUpdate?.(changed);
    const running = isRunning(this.hass);
    const back = running && !this._running;
    this._running = running;
    if (this.hass && this.device && (back || this._loadedFor !== this.device.entry_id)) {
      // Liste de l'ancien robot : jamais affichée pour le nouveau (même robot : gardée le temps de la relire).
      if (this._itemsFor !== this.device.entry_id) this._items = undefined;
      this._loadedFor = this._itemsFor = this.device.entry_id;
      this._reload();
    }
    // Étage = carte enregistrée (floorId), pas la carte en direct dont l'identifiant change.
    const mapId = this.model?.floorId;
    if (!changed.has("model") || mapId === undefined) return;
    // Autre étage pendant l'édition : les pièces et zones choisies n'y existent pas. Celles d'une
    // programmation qui a déjà son étage sont gardées : verrouillée ailleurs, elle les y retrouve.
    if (this._mapId !== undefined && mapId !== this._mapId && this._draft?.schedule.mapId == null) {
      this._rooms = EMPTY_SELECTION;
      this._zones = EMPTY_SHAPES;
    }
    this._mapId = mapId;
  }
  /** Le brouillon ouvert a été modifié (avertissement avant de changer d'onglet). */
  private _changed = false;

  private _loadedFor?: string;
  /** Robot de la liste affichée. */
  private _itemsFor?: string;
  /** Liste illisible : pas de nombre dans le titre (« 0 » serait faux). */
  @state() private _listError?: Message;
  /** Home Assistant était prêt au dernier affichage : une liste lue avant (incomplète) ou pendant une coupure est relue. */
  private _running = false;

  /** Éditeur de HA depuis l'éditeur : quitter la page perd les modifications en cours. */
  private _openDraftInHa(id: string | undefined) {
    if (!this.isDirty() || confirm(this.t("unsaved_confirm"))) openInHa(id);
  }

  isDirty(): boolean {
    return (!!this._draft && this._changed) || (this._robotEditing && !!this._robot?.isDirty());
  }

  /** État réel de l'automatisation (basculée ailleurs dans HA aussi). */
  private _enabled(item: RobotAutomation): boolean {
    const state = this.hass?.states[item.entityId];
    return state ? state.state === "on" : item.enabled;
  }


  private _reloadSeq = 0;

  private async _reload(): Promise<void> {
    // Plusieurs relectures peuvent se croiser (enregistrement puis bascule) : seule la
    // dernière compte, une réponse plus ancienne n'écrase pas la liste.
    const seq = ++this._reloadSeq;
    try {
      const items = await listRobotAutomations(this.hass!, this.device!);
      if (seq !== this._reloadSeq) return;
      this._items = items;
      if (this._message === this._listError) this._message = undefined;
      this._listError = undefined;
    } catch (err) {
      if (seq !== this._reloadSeq) return;
      this._items = [];
      this._message = this._listError = this._failure(err);
    }
  }

  /** Étages connus du robot : une ancienne valeur (carte en direct) n'est réinterprétée que hors de cette liste. */
  private get _floors(): number[] {
    return knownFloorsOf(this.vacuum);
  }

  /** Étage sélectionné sur le robot (attribut de l'aspirateur, sinon carte affichée). */
  private _selectedFloor(): number | undefined {
    const attr = Number(this.vacuum?.attributes.selected_map_id);
    return Number.isFinite(attr) && this.vacuum?.attributes.selected_map_id != null ? attr : this.model?.floorId;
  }

  /**
   * Programmation d'un autre étage que celui affiché : ses pièces et zones n'existent
   * pas sur cette carte ; seules l'heure, les jours et les options restent modifiables.
   */
  private _locked(d?: SimpleSchedule): boolean {
    const floor = d ? scheduleFloor(d.mapId, this.model, this._floors) : null;
    return !!d && usesMap(d) && floor != null && this.model?.floorId !== undefined && floor !== this.model.floorId;
  }

  mapState(): MapState {
    if (this._robotEditing && this._robot) return this._robot.mapState();
    if (this._locked(this._draft?.schedule)) return { shapes: EMPTY_SHAPES, selected: EMPTY_SELECTION, hideRestrictions: false };
    const mode = this._draft?.schedule.mode;
    if (mode === "rooms") return { shapes: EMPTY_SHAPES, selected: this._rooms, hideRestrictions: false };
    if (mode === "zone") return { shapes: this._zones, selected: EMPTY_SELECTION, hideRestrictions: false };
    return { shapes: EMPTY_SHAPES, selected: EMPTY_SELECTION, hideRestrictions: false };
  }

  onMapTap(detail: MapTapDetail): void {
    if (this._robotEditing) {
      this._robot?.onMapTap(detail);
      return;
    }
    if (this._draft?.schedule.mode !== "rooms" || !detail.room || this._locked(this._draft.schedule)) return;
    const next = new Set(this._rooms);
    next.has(detail.room) ? next.delete(detail.room) : next.add(detail.room);
    this._rooms = next;
    this._changed = true;
  }

  onShapeChange(shape: Shape): void {
    if (this._locked(this._draft?.schedule)) return;
    this._zones = this._zones.map((z) => (z.id === shape.id ? shape : z));
    this._changed = true;
  }

  onShapeDelete(shape: Shape): void {
    if (this._locked(this._draft?.schedule)) return;
    this._zones = this._zones.filter((z) => z.id !== shape.id);
    this._changed = true;
  }

  // --- Édition ------------------------------------------------------------

  private _edit(item?: RobotAutomation): void {
    this._message = undefined;
    // Nom par défaut (« Aspirateur 10:00 ») non repris : il suivra l'heure à l'enregistrement.
    // Complétée dans HA : ses bases, les ajouts HA à part (gardés tels quels).
    const base = item?.simple ?? item?.editable?.schedule;
    const schedule = base
      ? {
          ...base,
          name: this._editableName(base),
          days: [...base.days],
          extraTimes: [...base.extraTimes],
          triggers: base.triggers.map((t) => ({ ...t })),
          conditions: base.conditions.map((c) => ({ ...c })),
        }
      : newSchedule();
    this._draft = { schedule, source: item, id: item?.id ?? newAutomationId(), foreign: item?.editable?.foreign, opening: {} };
    this._settingsOpen = Object.keys(schedule.settings).length > 0;
    this._changed = false;
    this._rooms = new Set(schedule.rooms);
    this._zones = schedule.zones.map(
      (p): Shape => ({ id: newShapeId(), kind: "rect", style: "zone", points: p.slice(0, 4) as Shape["points"] }),
    );
  }

  /** Moment du nom par défaut : l'heure, ou sans heure fixe le premier déclencheur. */
  private _defaultWhen(s: SimpleSchedule): string {
    return s.timeEnabled ? s.time : `· ${this.t(`trigger_kind_${s.triggers[0]?.kind ?? "time"}` as StringKey)}`;
  }

  /** Nom à proposer : vide si c'est un nom par défaut (il suivra l'heure ou le déclencheur). */
  private _editableName(s: SimpleSchedule): string {
    const robots = [scheduleRobotName(this.device, this.t("robot_name")), this.t("robot_name")];
    if (!editableName(s, robots)) return "";
    return robots.some((r) => s.name === defaultScheduleName(r, this._defaultWhen(s))) ? "" : s.name;
  }

  /**
   * Pièces d'un nettoyage complet en plusieurs passages : celles de l'étage affiché, dans leur
   * ordre de nettoyage (masquées exclues). Pas de carte : celles déjà enregistrées.
   */
  private _passRooms(d: SimpleSchedule): number[] {
    const shown = allRoomsOf(this.model);
    return shown.length ? shown : d.rooms;
  }

  /**
   * Ferme l'éditeur. `opening` : celle dont la réponse vient d'arriver ; annulée pendant
   * l'envoi, elle a pu laisser la place à une autre, qui reste ouverte avec ses modifications.
   * @returns faux si c'est une autre ouverture (ou aucune) qui est à l'écran.
   */
  private _close(opening = this._draft?.opening): boolean {
    if (!this._draft || this._draft.opening !== opening) return false;
    this._draft = undefined;
    this._changed = false;
    this._zones = EMPTY_SHAPES;
    this._rooms = EMPTY_SELECTION;
    return true;
  }

  /** Contexte des rendus de l'éditeur (schedule-editor-parts.ts). */
  private _editorCtx(): ScheduleEditorCtx {
    return {
      hass: this.hass!,
      device: this.device,
      t: (key, vars) => this.t(key, vars),
      format: (obj, state) => this.format(obj, state),
      entity: (platform, key) => this.entity(platform, key),
      patch: (patch) => this._patch(patch),
    };
  }

  private _patch(patch: Partial<SimpleSchedule>): void {
    if (!this._draft) return;
    this._draft = { ...this._draft, schedule: { ...this._draft.schedule, ...patch } };
    this._changed = true;
  }

  private _addZone(): void {
    if (!this.mapView || this._zones.length >= MAX_ZONES) return;
    const [x, y] = this.mapView.centerMm();
    const shift = this._zones.length * 300;
    this._zones = [...this._zones, rectAround(x + shift, y - shift, DEFAULT_ZONE_SIZE, "zone")];
    this._changed = true;
  }

  /**
   * Programmation telle qu'elle est à l'écran, pièces et zones choisies sur la carte comprises
   * (choisies sur son étage, elles sont gardées même si un autre est affiché depuis).
   */
  private _edited(d: SimpleSchedule): SimpleSchedule {
    return { ...d, rooms: d.mode === "rooms" ? [...this._rooms] : d.rooms, zones: d.mode === "zone" ? this._zones.map(normalized) : d.zones };
  }

  /** Automatisation à écrire. `source` : celle de HA, dont les ajouts et modifications sont gardés. */
  private _configOf(d: SimpleSchedule, device: DeviceInfo, vacuum: string, id: string, source?: Record<string, any>): Record<string, any> {
    // Autre étage : pièces, zones et carte d'origine conservées telles quelles.
    const schedule: SimpleSchedule = this._locked(d)
      ? { ...d, mapId: scheduleFloor(d.mapId, this.model, this._floors) }
      : {
          ...d,
          // Nettoyage complet en plusieurs passages : toutes les pièces (non masquées) de l'étage.
          rooms: d.mode === "rooms" ? d.rooms : allRoomsPasses(d) ? this._passRooms(d) : [],
          zones: d.mode === "zone" ? d.zones : [],
          namedZones: d.mode === "named" ? d.namedZones : [],
          mapId: usesMap(d) ? (this.model?.floorId ?? d.mapId) : null,
        };
    // Heures triées : la plus tôt est l'heure affichée (titre, tri de la liste).
    const times = [schedule.time, ...schedule.extraTimes].sort();
    schedule.time = times[0];
    schedule.extraTimes = times.slice(1);
    // Sans heure fixe : nom par défaut d'après le premier déclencheur (« Robot · Quand tout le monde part »).
    const built = buildConfig(schedule, targetsOf(device, vacuum), id, defaultScheduleName(scheduleRobotName(device, this.t("robot_name")), this._defaultWhen(schedule)));
    // Une programmation existante garde ce qui a été ajouté ou modifié dans l'éditeur de HA.
    return mergeConfig(source, built, schedule.presenceEntities === null);
  }

  /**
   * Modifiée ici, et peut-être ailleurs pendant l'édition : les deux modifications réunies.
   * @param current automatisation telle qu'elle est maintenant dans Home Assistant
   * @returns undefined si elles se contredisent, ou si l'éditeur ne sait plus lire cette version.
   */
  private _merged(draft: Draft, edited: SimpleSchedule, current: Record<string, any>): SimpleSchedule | undefined {
    const named = (s: SimpleSchedule | undefined) => s && { ...s, name: this._editableName(s) };
    const read = (config: Record<string, any>) => named(parseConfig(config) ?? parseEditable(config)?.schedule);
    const theirs = read(current);
    // Réponse de l'essai précédent perdue : la version de HA est celle envoyée d'ici, pas celle d'un autre.
    const mine = !!draft.sent && same(read(draft.sent), theirs);
    const opened = mine ? theirs : named(draft.source?.simple ?? draft.source?.editable?.schedule);
    return opened && theirs && mergeSchedules(opened, edited, theirs);
  }

  /** @param openInEditor puis ouvrir l'automatisation dans l'éditeur de HA (« Plus de … »). */
  private async _save(openInEditor = false): Promise<void> {
    const device = this.device;
    const vacuum = device && vacuumEntityOf(device);
    if (!this._draft || !this.hass || !device || !vacuum) return;
    const { id, source, opening } = this._draft;
    const floor = this.model?.floorId;
    let current: Record<string, any> | undefined;
    // Programmation existante, relue juste avant de l'écrire : la liste affichée peut dater (écran
    // resté ouvert), et l'automatisation avoir été modifiée ou supprimée ailleurs pendant l'édition.
    if (source && !(await this._act(async () => (current = await readAutomationFile(this.hass!, id))))) return;
    await this.updateComplete;
    // Annulée pendant la relecture, même rouverte depuis : rien n'est écrit.
    const draft = this._draft;
    if (draft?.opening !== opening) return;
    // Ce qui est à l'écran maintenant : la carte a pu arriver, ou changer d'étage, entre-temps
    // (les pièces choisies sur l'ancien sont alors oubliées).
    const locked = this._locked(draft.schedule);
    if (!this._canSave(draft.schedule, locked)) {
      if (this.model?.floorId !== floor) this._message = { text: this.t("error_other_map"), error: true };
      return;
    }
    let schedule: SimpleSchedule | undefined = this._edited(draft.schedule);
    if (source && !current && !confirm(this.t("schedule_gone_confirm"))) return;
    if (current) schedule = this._merged(draft, schedule, current);
    if (!schedule) {
      // Liste relue : « Annuler » puis « Modifier » repart de la version actuelle.
      await this._reload();
      this._message = { text: this.t("schedule_changed_elsewhere"), error: true };
      return;
    }
    const config = this._configOf(schedule, device, vacuum, id, current ?? source?.config);
    draft.sent = config;
    let warning: string | undefined;
    const ok = await this._act(async () => {
      warning = await saveAutomation(this.hass!, config, () => this.hass);
    }, this.t("saved_automation"));
    if (ok) {
      notifySchedulesChanged();
      const closed = this._close(opening);
      // Rangement impossible (étiquette, catégorie) : message gardé à l'écran, pas de départ.
      // Entité pas encore apparue : départ quand même, le rangement se refera au prochain
      // enregistrement.
      if (closed && openInEditor && typeof config.id === "string" && (!warning || warning === ORGANISE_ENTITY_NOT_FOUND)) {
        openInHa(config.id);
        return;
      }
      await this._reload();
      if (warning) {
        const detail = warning === ORGANISE_ENTITY_NOT_FOUND ? this.t("automation_not_found_yet") : warning;
        this._message = { text: this.t("category_not_applied", { error: detail }), error: true };
      }
    }
  }

  private async _toggle(item: RobotAutomation): Promise<void> {
    await this._act(() => this.hass!.callService("automation", this._enabled(item) ? "turn_off" : "turn_on", { entity_id: item.entityId }));
    notifySchedulesChanged();
    await this._reload();
  }

  /** @returns vrai si l'automatisation a été supprimée. */
  private async _delete(item: RobotAutomation): Promise<boolean> {
    if (!item.id || !confirm(this.t("delete_schedule_confirm"))) return false;
    const ok = await this._act(() => deleteAutomation(this.hass!, item.id!));
    if (ok) notifySchedulesChanged();
    await this._reload();
    return ok;
  }

  private async _run(item: RobotAutomation): Promise<void> {
    // Automatisation « avancée » : le lancement manuel saute toutes ses conditions.
    if (!item.simple && !confirm(this.t("run_advanced_confirm", { name: item.name }))) return;
    // Lancement manuel = conditions sautées : il ne doit pas nettoyer des pièces d'un autre étage.
    const base = item.simple ?? item.editable?.schedule;
    const mapId = base && usesMap(base) ? scheduleFloor(base.mapId, this.model, this._floors) : null;
    const floor = this._selectedFloor();
    if (mapId != null && floor !== undefined && mapId !== floor) {
      this._message = { text: this.t("schedule_run_other_map"), error: true };
      return;
    }
    await this._act(
      () => this.hass!.callService("automation", "trigger", { entity_id: item.entityId, skip_condition: true }),
      // L'attente « maison vide » est une action, pas une condition : même lancée à la main,
      // la programmation attend que personne ne soit là (jusqu'au délai) avant de nettoyer.
      base?.presence === "wait" && !isOff(base, "dc:wait_away")
        ? this.t("schedule_started_wait", { hours: base.waitHours })
        : this.t("schedule_started"),
    );
  }

  // --- Rendu --------------------------------------------------------------

  /** Contexte des résumés (schedule-summary.ts). */
  private _summaryCtx(): SummaryCtx {
    return { hass: this.hass, t: (key, vars) => this.t(key, vars), format: (obj, state) => this.format(obj, state), model: this.model, floors: this._floors };
  }

  private _renderItem(item: RobotAutomation) {
    const s = item.simple ?? item.editable?.schedule;
    const ctx = this._summaryCtx();
    const outdated = recheckOutdated(item.config) ? this.t("schedule_recheck_outdated") : "";
    return html`<div class="item">
      ${renderSwitch(this._enabled(item), () => this._toggle(item), item.name)}
      <div class="grow">
        <div class="title">${s?.timeEnabled ? `${s.time} · ` : ""}${item.name}</div>
        <div class="sub">${s ? [scheduleSummary(ctx, s), foreignSummary(ctx, item.editable?.foreign), outdated].filter(Boolean).join(" · ") : advancedSummary(ctx, item)}</div>
      </div>
      <button class="icon-button" title=${this.t("run_now")} aria-label=${this.t("label_value", { label: this.t("run_now"), value: item.name })} @click=${() => this._run(item)}>${icon(mdiPlayCircleOutline)}</button>
      ${s
        ? html`<button class="icon-button" title=${this.t("edit")} aria-label=${this.t("label_value", { label: this.t("edit"), value: item.name })} @click=${() => this._edit(item)}>${icon(mdiPencil)}</button>`
        : item.id
          ? html`<button class="icon-button" title=${this.t("open_in_ha")} aria-label=${this.t("label_value", { label: this.t("open_in_ha"), value: item.name })} @click=${() => openInHa(item.id)}>${icon(mdiOpenInNew)}</button>`
          : nothing}
    </div>`;
  }

  private _renderList() {
    // Configuration des automatisations : réservée aux administrateurs, elle n'a pas été lue
    // (« 0 » et « aucune programmation » seraient faux).
    if (!isAdmin(this.hass)) {
      return html`<h3 class="block-title">${this.t("ha_schedules")}</h3>
        <div class="hint">${this.t("admin_only_schedules")}</div>`;
    }
    const items = this._items;
    const open = this._listOpen;
    return html`
      ${renderFoldHeader(this.t("ha_schedules"), this._listError ? undefined : items?.length, this.t("ha_schedules_desc"), open, "dc-ha-schedules", () => (this._listOpen = !open))}
      ${renderFoldBody(
        open,
        "dc-ha-schedules",
        html`${items === undefined
            ? html`<div class="hint center">…</div>`
            : items.length
              ? html`<div class="list">${items.map((i) => this._renderItem(i))}</div>`
              : html`<div class="hint center">${this.t("no_schedule")}</div>`}
          <button class="btn outline" @click=${() => this._edit()}>${icon(mdiPlus, 18)} ${this.t("new_schedule")}</button>
          <div class="hint"><em>${this.t("schedules_hint_automations")}</em></div>`,
      )}
    `;
  }

  /** Programmation enregistrable (même règle pour « Enregistrer » et « Plus de … » dans HA). */
  private _canSave(d: SimpleSchedule, locked: boolean): boolean {
    return (
      !this._busy &&
      (d.timeEnabled ? timesValid([d.time, ...d.extraTimes]) : d.triggers.length > 0) &&
      d.triggers.every(triggerValid) &&
      d.conditions.every(conditionValid) &&
      !awayOnCustomPresence(d) &&
      d.days.length > 0 &&
      (d.mode !== "rooms" || this._rooms.size > 0) &&
      (d.mode !== "zone" || this._zones.length > 0) &&
      (d.mode !== "named" || d.namedZones.length > 0) &&
      // Autre étage affiché : ses pièces ne sont pas celles de la programmation.
      (!allRoomsPasses(d) || (locked ? d.rooms : this._passRooms(d)).length > 0)
    );
  }

  /** « Plus de déclencheurs / conditions » : enregistre ce qui est saisi, puis l'éditeur de HA. */
  private _renderMoreInHa(label: string, d: SimpleSchedule, locked: boolean) {
    return html`<button class="btn outline" ?disabled=${!this._canSave(d, locked)} @click=${() => this._save(true)}>
      ${icon(mdiOpenInNew, 18)} ${label}
    </button>`;
  }

  private _renderEditor(draft: Draft) {
    const d = draft.schedule;
    const sel = this.entity("select", "suction_level");
    const suctions = choicesOf(sel, d.suction);
    const locked = this._locked(d);
    const ctx = this._editorCtx();
    return html`
      ${renderWhenBlock(ctx, d, draft.foreign)}
      ${locked
        ? html`<div class="hint">${scheduleSummary(this._summaryCtx(), this._edited(d))}</div>
            <div class="message">${this.t("schedule_locked_other_map")}</div>`
        : renderChoice(
            nothing,
            this.t("what"),
            [
              { value: "all" as const, label: this.t("mode_all") },
              { value: "rooms" as const, label: this.t("mode_rooms") },
              { value: "zone" as const, label: this.t("mode_zone") },
              // Zones de nettoyage nommées de l'étage (éditeur de carte) : proposées s'il y en a.
              ...(zonesOf(this.localFloor).length || d.mode === "named" ? [{ value: "named" as const, label: this.t("mode_named_zones") }] : []),
            ],
            d.mode,
            // Les pièces enregistrées sont celles de l'ancien choix ; celles touchées sur la carte restent.
            (mode) => mode !== d.mode && this._patch({ mode, rooms: [] }),
          )}
      ${d.mode === "rooms" && !locked
        ? html`<div class="hint">${this._rooms.size ? this.t("rooms_selected", { count: this._rooms.size }) : this.t("select_rooms")}</div>
            ${renderRoomButtons(this.model?.rooms ?? [], this._rooms, this.t("mode_rooms"), (detail) => this.onMapTap(detail))}`
        : nothing}
      ${d.mode === "zone" && !locked
        ? html`<button class="btn outline" ?disabled=${this._zones.length >= MAX_ZONES} @click=${this._addZone}>${icon(mdiPlus, 18)} ${this.t("add_zone")}</button>`
        : nothing}
      ${d.mode === "named" && !locked ? renderNamedZonePicker(ctx, d, this.localFloor) : nothing}
      ${renderRepeats(icon(mdiRepeat, 18), this.t("passes"), d.repeats, (repeats) => this._patch({ repeats }))}
      ${allRoomsPasses(d) && !locked ? html`<div class="hint">${this.t("passes_all_rooms")}</div>` : nothing}
      ${suctions.length
        ? renderChoice(
            icon(mdiFan, 18),
            this.t("suction"),
            [{ value: null as string | null, label: this.t("unchanged") }, ...suctions.map((o) => ({ value: o as string | null, label: sel ? this.format(sel, o) : o }))],
            d.suction,
            (suction) => this._patch({ suction }),
          )
        : nothing}
      ${d.suction ? renderOff(ctx, d, "dc:suction") : nothing}
      ${renderScheduleSettings(ctx, d, this._settingsOpen)}
      ${renderConditionsBlock(ctx, d, draft.foreign, draft.source?.simple ?? draft.source?.editable?.schedule)}
      ${this._renderMoreInHa(this.t("more_settings"), d, locked)}
      <div class="hint">${this.t("more_in_ha_hint")}</div>
      <div class="actions">
        <button class="btn primary big" ?disabled=${!this._canSave(d, locked)} @click=${() => this._save()}>
          ${this.t("save")}
        </button>
        <button class="btn" @click=${() => this._close()}>${this.t("cancel")}</button>
      </div>
      ${draft.source?.id
        ? html`<div class="actions">
            <button class="btn" @click=${() => this._openDraftInHa(draft.source!.id)}>${icon(mdiOpenInNew, 18)} ${this.t("open_in_ha")}</button>
            <button class="btn danger" @click=${() => this._delete(draft.source!).then((done) => done && this._close(draft.opening))}>${icon(mdiDelete, 18)} ${this.t("delete")}</button>
          </div>`
        : nothing}
    `;
  }

  render() {
    return html`<div class="block" ?hidden=${this._robotEditing}>
        ${this._draft ? this._renderEditor(this._draft) : this._renderList()}
        ${renderMessage(this._message)}
      </div>
      ${this._draft
        ? nothing
        : html`<dc-robot-schedules
            ?console=${this.consoleLook}
            .hass=${this.hass}
            .device=${this.device}
            .model=${this.model}
            .mapView=${this.mapView}
            @robot-editing=${(e: CustomEvent<{ editing: boolean }>) => (this._robotEditing = e.detail.editing)}
          ></dc-robot-schedules>`}`;
  }

  static styles = schedulesStyles;
}
