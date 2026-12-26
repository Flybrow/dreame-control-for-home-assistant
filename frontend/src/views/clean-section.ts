// <dc-clean-section> : nettoyage complet, par pièces ou par zones.

import { html, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import { callDreame, callVacuum, errorText, isAdmin, selectOption } from "../api";
import { icon, mdiDelete, mdiPencil, mdiBroom, mdiBullseye, mdiFan, mdiGamepad, mdiMapMarker, mdiHomeImportOutline, mdiPause, mdiPlay, mdiPlus, mdiRepeat, mdiStop } from "../icons";
import type { HassEntity } from "../ha-types";
import type { MapTapDetail } from "../map/map-view";
import { normalized, pointAt, rectAround, type Shape } from "../map/shapes";
import { hasZone, mapObjects, objectZoneAt, type MapObject, type Rect } from "../map/object-zone";
import { furnitureLabel } from "../map/furniture-types";
import { zonesOf } from "../map/local-map";
import { allRoomsOf } from "../map/room-order";
import { zonesAfterObjectTap } from "./zone-rules";
import { EMPTY_SELECTION, SectionBase, type MapState } from "./section";
import { canResume, isAvailable, replacesTask, vacuumActions, waitsAtBase } from "./vacuum-actions";
import { sectionStyles } from "./styles";
import { renderChoice, renderError, renderFoldBody, renderFoldHeader, renderRepeats, renderRoomButtons, renderSegmented } from "./widgets";
import { entityLabel, isUsable } from "./entity-controls";
import { QUICK_SELECTS } from "./clean-settings";
import "./remote-control";
import { haptic } from "../haptics";

type Mode = "all" | "rooms" | "zone" | "point";

/** Nombre maximal de zones d'un nettoyage, comme dans l'appli. */
export const MAX_ZONES = 5;
export const DEFAULT_ZONE_SIZE = 1500;

@customElement("dc-clean-section")
export class DcCleanSection extends SectionBase {
  @state() private _mode: Mode = "all";
  @state() private _selected: ReadonlySet<number> = EMPTY_SELECTION;
  @state() private _zones: Shape[] = [];
  @state() private _repeats = 1;
  @state() private _remote = false;
  /** Carte Lovelace : « Réglages du nettoyage » repliés à chaque affichage, dépliés au toucher. */
  @state() private _settingsOpen = false;

  @state() private _target?: Shape;
  /** Zone posée d'office en passant en mode Zone, pas encore touchée : un meuble touché la remplace. */
  private _autoZone?: string;
  /** Étage (carte enregistrée) de la sélection en cours : un autre étage a d'autres pièces. */
  private _mapId?: number;
  /** Tableau de formes stable tant que le point visé ne change pas (pas de redessin à chaque hass). */
  private _pointShapes: { target?: Shape; shapes: Shape[] } = { shapes: [] };

  protected willUpdate(changed: Map<string, unknown>): void {
    super.willUpdate?.(changed);
    const mapId = this.model?.floorId;
    if (!changed.has("model") || mapId === undefined) return;
    if (this._mapId !== undefined && mapId !== this._mapId) {
      this._selected = EMPTY_SELECTION;
      this._zones = [];
      this._target = undefined;
    }
    this._mapId = mapId;
  }

  mapState(): MapState {
    if (this._mode !== "point") return { shapes: this._zones, selected: this._selected, hideRestrictions: false };
    const target = this._target;
    if (this._pointShapes.target !== target) this._pointShapes = { target, shapes: target ? [target] : [] };
    return { shapes: this._pointShapes.shapes, selected: this._selected, hideRestrictions: false };
  }

  onMapTap(detail: MapTapDetail): void {
    if (this._mode === "point") {
      this._target = pointAt(detail.mm[0], detail.mm[1]);
      return;
    }
    if (this._mode === "zone") {
      this._objectTap(detail.mm);
      return;
    }
    if (this._mode !== "rooms" || !detail.room) return;
    haptic("selection");
    const next = new Set(this._selected);
    next.has(detail.room) ? next.delete(detail.room) : next.add(detail.room);
    this._selected = next;
  }

  /** Meuble ou tapis touché en mode Zone : une zone qui l'entoure (le toucher encore la retire). */
  private _objectTap([x, y]: [number, number]): void {
    const rect = this.model ? objectZoneAt(this.model, zonesOf(this.localFloor), x, y) : null;
    if (rect) this._toggleObjectZone(rect);
  }

  /** Zone d'un meuble ou d'un tapis ajoutée ou retirée (carte ou liste). */
  private _toggleObjectZone(rect: Rect): void {
    const next = zonesAfterObjectTap(this._zones, rect, this._autoZone, MAX_ZONES);
    if (next === this._zones) return;
    haptic("selection");
    this._zones = next;
    this._autoZone = undefined;
  }

  /** Zones nommées (leur nom), meubles et tapis (type · pièce, numérotés s'ils se répètent). */
  private _objects(): Array<{ object: MapObject; label: string }> {
    if (!this.model) return [];
    const model = this.model;
    const named = mapObjects(model, zonesOf(this.localFloor)).map((object) => {
      if (object.kind === "zone") return { object, label: object.name ?? "" };
      const kind = this.t(object.kind === "carpet" ? "object_carpet" : furnitureLabel(object.type));
      const room = model.rooms.find((r) => r.id === object.room)?.name;
      return { object, label: room ? `${kind} · ${room}` : kind };
    });
    const total = new Map<string, number>();
    for (const n of named) total.set(n.label, (total.get(n.label) ?? 0) + 1);
    const seen = new Map<string, number>();
    return named.map((n) => {
      if ((total.get(n.label) ?? 0) < 2) return n;
      const k = (seen.get(n.label) ?? 0) + 1;
      seen.set(n.label, k);
      return { ...n, label: `${n.label} ${k}` };
    });
  }

  /** Sous « Ajouter une zone » : les meubles et tapis à cocher, en plus du toucher sur la carte. */
  private _renderObjects() {
    const objects = this._objects();
    if (!objects.length) return nothing;
    const full = this._zones.length >= MAX_ZONES;
    return html`<div class="hint">${this.t("zone_objects")}</div>
      <div class="actions" role="group" aria-label=${this.t("zone_objects")}>
      ${objects.map(({ object, label }) => {
        const on = hasZone(this._zones, object.zone);
        return html`<button class="btn ${on ? "primary" : "outline"}" aria-pressed=${on ? "true" : "false"} ?disabled=${!on && full} @click=${() => this._toggleObjectZone(object.zone)}>
          ${label}
        </button>`;
      })}
    </div>`;
  }

  /** Zone touchée sans être déplacée : le meuble ou le tapis dessous compte (retirer sa zone). */
  onShapeTap(shape: Shape, mm: [number, number]): void {
    if (this._mode === "zone" && shape.style === "zone") this._objectTap(mm);
  }

  onShapeChange(shape: Shape): void {
    if (shape.kind === "point") {
      this._target = shape;
      return;
    }
    this._zones = this._zones.map((z) => (z.id === shape.id ? shape : z));
    if (shape.id === this._autoZone) this._autoZone = undefined;
  }

  onShapeDelete(shape: Shape): void {
    this._zones = this._zones.filter((z) => z.id !== shape.id);
  }

  /** Depuis le menu de la carte : passe en mode Pièces et ajoute la pièce à la sélection. */
  selectRoom(id: number): void {
    if (this._mode !== "rooms") this._setMode("rooms");
    if (!this._selected.has(id)) this._selected = new Set([...this._selected, id]);
  }

  private _setMode(mode: Mode): void {
    this._mode = mode;
    if (mode !== "rooms") this._selected = EMPTY_SELECTION;
    if (mode !== "zone") this._zones = [];
    if (mode !== "point") this._target = undefined;
    if (mode === "zone" && !this._zones.length) {
      this._addZone();
      // Posée d'office (pas demandée) : un meuble touché la remplacera tant qu'elle n'a pas bougé.
      this._autoZone = this._zones[0]?.id;
    }
  }

  private _addZone(): void {
    if (!this.mapView || this._zones.length >= MAX_ZONES) return;
    const [x, y] = this.mapView.centerMm();
    // Décalage léger pour ne pas empiler les zones exactement.
    const shift = this._zones.length * 300;
    this._zones = [...this._zones, rectAround(x + shift, y - shift, DEFAULT_ZONE_SIZE, "zone")];
  }

  /**
   * Pièces d'un nettoyage complet en plusieurs passages (étage affiché) ; aucune sans carte
   * enregistrée : le robot refuse alors un nettoyage par pièces.
   */
  private _fullRooms(): number[] {
    return this.vacuum?.attributes.has_saved_map === false ? [] : allRoomsOf(this.model);
  }

  /** Mode complet avec plusieurs passages : les pièces de l'étage affiché, sinon aucune. */
  private _allRoomsRepeated(): number[] {
    return this._mode === "all" && this._repeats > 1 ? this._fullRooms() : [];
  }

  /** Pièces ou zones choisies (aucune hors de ces deux modes). */
  private get _count(): number {
    return this._mode === "zone" ? this._zones.length : this._selected.size;
  }

  /**
   * Le bouton principal reprend la tâche interrompue, quoi qu'on ait choisi. Sauf pendant une
   * recharge à la base, d'où le robot repartira seul : les pièces ou zones choisies passent avant.
   */
  private _resumes(vac: HassEntity): boolean {
    return canResume(vac) && !(waitsAtBase(vac) && this._count > 0);
  }

  /** Démarrer : bouton bloqué jusqu'à la réponse (pas de double envoi sur un double-clic). */
  private async _start(): Promise<void> {
    if (this._sending) return;
    this._sending = true;
    try {
      await this._startNow();
    } catch {
      // Refus déjà signalé par Home Assistant.
    } finally {
      this._sending = false;
    }
  }

  private async _startNow(): Promise<void> {
    const vac = this.vacuum;
    if (!vac || !this.hass) return;
    // Même condition que le libellé « Reprendre » : seule une tâche interrompue reprend ;
    // une erreur sans tâche en cours démarre la sélection choisie.
    const rooms = this._allRoomsRepeated();
    if (this._resumes(vac) || (this._mode === "all" && !rooms.length)) {
      await callVacuum(this.hass, "start", vac.entity_id);
      return;
    }
    // Remplace la tâche en cours : même confirmation que « Aller ici ».
    if (replacesTask(vac) && !confirm(this.t("replace_task_confirm"))) return;
    if (rooms.length) {
      // Le robot ne répète pas son nettoyage complet : toutes les pièces, en plusieurs passages.
      await callDreame(this.hass, "vacuum_clean_segment", vac.entity_id, { segments: rooms, repeats: this._repeats });
    } else if (this._mode === "zone" && this._zones.length) {
      await callDreame(this.hass, "vacuum_clean_zone", vac.entity_id, {
        zone: this._zones.map(normalized),
        repeats: this._repeats,
      });
    } else if (this._mode === "rooms" && this._selected.size) {
      // Ordre de nettoyage = ordre de sélection.
      await callDreame(this.hass, "vacuum_clean_segment", vac.entity_id, {
        segments: [...this._selected],
        repeats: this._repeats,
      });
    }
  }

  /** Aller à un point ou nettoyer autour (nettoyage localisé). */
  @state() private _sending = false;

  private async _point(spot: boolean): Promise<void> {
    const vac = this.vacuum;
    const t = this._target;
    if (!vac || !t || !this.hass || this._sending) return;
    // Remplace la tâche en cours : même confirmation que le menu d'appui long.
    if (replacesTask(vac) && !confirm(this.t("replace_task_confirm"))) return;
    const [x, y] = t.points;
    // Pas de double envoi : bouton bloqué jusqu'à la réponse.
    this._sending = true;
    try {
      if (spot) await callDreame(this.hass, "vacuum_clean_spot", vac.entity_id, { points: [[x, y]], repeats: this._repeats });
      else await callDreame(this.hass, "vacuum_goto", vac.entity_id, { x, y });
    } catch {
      // Refus déjà signalé par Home Assistant.
    } finally {
      this._sending = false;
    }
  }

  private _call(service: string): void {
    const vac = this.vacuum;
    if (vac && this.hass) callVacuum(this.hass, service, vac.entity_id).catch(() => undefined);
  }

  /** Modes rapides proposés par le robot (n'apparaissent que s'il les gère). */
  private _renderModes() {
    return QUICK_SELECTS.map((key) => {
      const sel = this.entity("select", key);
      if (!isUsable(sel)) return nothing;
      const options: string[] = sel.attributes.options;
      return renderChoice(
        nothing,
        entityLabel(sel, this.device),
        options.map((o) => ({ value: o, label: this.format(sel, o) })),
        sel.state,
        (option) => this.hass && selectOption(this.hass, sel.entity_id, option),
      );
    });
  }

  private _renderSuction() {
    const sel = this.entity("select", "suction_level");
    const options: string[] = sel?.attributes.options ?? [];
    if (!sel || !options.length) return nothing;
    return renderChoice(
      icon(mdiFan, 18),
      this.t("suction"),
      options.map((o) => ({ value: o, label: this.format(sel, o) })),
      sel.state,
      (option) => this.hass && selectOption(this.hass, sel.entity_id, option),
    );
  }

  /** Valeurs actuelles des réglages (passages, aspiration, modes), résumé de la section repliée. */
  private _settingsSummary(withRepeats: boolean): string {
    const values = [this.entity("select", "suction_level"), ...QUICK_SELECTS.map((key) => this.entity("select", key))]
      .filter((sel): sel is HassEntity => isUsable(sel) && sel.state !== "unknown" && Array.isArray(sel.attributes.options))
      .map((sel) => this.format(sel, sel.state));
    return (withRepeats ? [`${this.t("passes")} ${this._repeats}×`, ...values] : values).join(" · ");
  }

  /**
   * « Réglages du nettoyage » : toujours affichés sur la page Dreame Control (console) ; repliables
   * sur la carte Lovelace, repliés par défaut avec le résumé des valeurs actuelles.
   */
  private _renderSettings(settings: unknown[], withRepeats: boolean) {
    if (!settings.length) return nothing;
    const title = this.t("block_clean_settings");
    if (this.hasAttribute("console")) return html`<div class="block"><h3 class="block-title">${icon(mdiFan, 18)} ${title}</h3>${settings}</div>`;
    const open = this._settingsOpen;
    return html`<div class="block">
      ${renderFoldHeader(title, undefined, open ? "" : this._settingsSummary(withRepeats), open, "dc-clean-settings", () => (this._settingsOpen = !open), icon(mdiFan, 18))}
      ${renderFoldBody(open, "dc-clean-settings", settings)}
    </div>`;
  }

  /** Pièces en boutons : sélection possible au clavier et aux lecteurs d'écran, pas seulement sur la carte. */
  private _renderRoomList() {
    return renderRoomButtons(this.model?.rooms ?? [], this._selected, this.t("mode_rooms"), (detail) => this.onMapTap(detail));
  }

  /** Raccourcis enregistrés dans l'appli (boutons « shortcut_N » des modèles compatibles). */
  private _renderShortcuts() {
    const shortcuts = Object.entries(this.device?.entities.button ?? {})
      .map(([key, id]) => ({ id: Number(/^shortcut_(\d+)$/.exec(key)?.[1]), state: this.hass?.states[id] }))
      .filter((s): s is { id: number; state: NonNullable<typeof s.state> } => Number.isFinite(s.id) && isUsable(s.state));
    if (!shortcuts.length) return nothing;
    // Renommer / supprimer : réservé aux administrateurs (comme dans l'appli, au propriétaire).
    const admin = isAdmin(this.hass);
    return html`
      <div class="row-label">${this.t("shortcuts")}</div>
      <div class="actions">
        ${shortcuts.map(({ id, state }) => {
          const name = entityLabel(state, this.device);
          return html`<span class="shortcut">
            <button class="btn outline" @click=${() => this.hass?.callService("button", "press", { entity_id: state.entity_id }).catch(() => undefined)}>${name}</button>
            ${admin
              ? html`<button class="btn icon-only" title=${this.t("rename")} aria-label=${`${this.t("rename")} ${name}`} @click=${() => this._renameShortcut(id, name)}>
                    ${icon(mdiPencil, 16)}
                  </button>
                  <button class="btn icon-only" title=${this.t("delete")} aria-label=${`${this.t("delete")} ${name}`} @click=${() => this._deleteShortcut(id, name)}>
                    ${icon(mdiDelete, 16)}
                  </button>`
              : nothing}
          </span>`;
        })}
      </div>
      ${renderError(this._shortcutError)}
    `;
  }

  @state() private _shortcutError?: string;

  private async _shortcutCall(service: string, data: Record<string, unknown>): Promise<void> {
    const vac = this.vacuum?.entity_id;
    if (!vac || !this.hass) return;
    this._shortcutError = undefined;
    try {
      await callDreame(this.hass, service, vac, data);
    } catch (err) {
      this._shortcutError = this.t("error_prefix", { error: errorText(err, this.hass) });
    }
  }

  private _renameShortcut(id: number, name: string): void {
    const next = prompt(this.t("shortcut_rename_prompt", { name }), name)?.trim();
    if (next && next !== name) this._shortcutCall("vacuum_rename_shortcut", { shortcut_id: id, shortcut_name: next });
  }

  private _deleteShortcut(id: number, name: string): void {
    if (confirm(this.t("shortcut_delete_confirm", { name }))) this._shortcutCall("vacuum_delete_shortcut", { shortcut_id: id });
  }

  private _renderRemote() {
    const vac = this.vacuum;
    return html`
      <button class="btn ${this._remote ? "primary" : ""}" @click=${() => (this._remote = !this._remote)}>
        ${icon(mdiGamepad, 18)} ${this.t("remote_control")}
      </button>
      ${this._remote && vac
        ? html`<div class="hint center">${this.t("remote_hint")}</div>
            <dc-remote .hass=${this.hass} .entityId=${vac.entity_id}></dc-remote>`
        : nothing}
    `;
  }

  render() {
    const vac = this.vacuum;
    if (!vac) return nothing;
    const actions = vacuumActions(vac);
    const paused = this._resumes(vac);
    const count = this._count;
    const ready = paused || this._mode === "all" || (this._mode !== "point" && count > 0);
    const startLabel = paused
      ? this.t("resume")
      : this._mode === "rooms" && count
        ? this.t("clean_rooms", { count })
        : this._mode === "zone" && count
          ? this.t("clean_zones", { count })
          : this.t("start");
    const modes: Array<[Mode, string]> = [
      ["all", this.t("mode_all")],
      ["rooms", this.t("mode_rooms")],
      ["zone", this.t("mode_zone")],
      ["point", this.t("mode_point")],
    ];
    // Passages : rangés avec les réglages du nettoyage (en tête), absents en mode complet sans carte.
    const repeats =
      this._mode !== "all" || this._fullRooms().length
        ? renderRepeats(icon(mdiRepeat, 18), this.t("passes"), this._repeats, (n) => (this._repeats = n))
        : nothing;
    // Plusieurs passages en nettoyage complet : l'explication suit le choix des passages.
    const allRepeatedHint =
      this._allRoomsRepeated().length && !paused ? html`<div class="hint">${this.t("passes_all_now")}</div>` : nothing;
    const settings = [repeats, allRepeatedHint, this._renderSuction(), ...this._renderModes()].filter((x) => x !== nothing);
    return html`
      <div class="block">
      <h3 class="block-title">${icon(mdiBroom, 18)} ${this.t("block_clean")}</h3>
      ${renderSegmented(
        modes.map(([value, label]) => ({ value, label })),
        this._mode,
        (m) => this._setMode(m),
        this.t("what"),
      )}
      ${this._mode === "rooms" && !count ? html`<div class="hint center">${this.t("select_rooms")}</div>` : nothing}
      ${this._mode === "rooms" ? this._renderRoomList() : nothing}
      ${this._mode === "zone"
        ? html`<div class="actions" style="align-items:center;justify-content:space-between;flex-wrap:nowrap">
            <span class="hint">${this.t("zone_hint")}</span>
            <button class="btn outline" style="flex-shrink:0;white-space:nowrap" ?disabled=${this._zones.length >= MAX_ZONES} @click=${this._addZone}>
              ${icon(mdiPlus, 18)} ${this.t("add_zone")}
            </button>
          </div>
          ${this._renderObjects()}`
        : nothing}
      ${this._mode === "point"
        ? html`<div class="hint center">${this._target ? this.t("point_ready") : this.t("point_hint")}</div>
            <div class="actions" style="flex-wrap:nowrap">
              <button class="btn primary big" ?disabled=${!this._target || this._sending || !isAvailable(vac)} @click=${() => this._point(false)}>${icon(mdiMapMarker, 18)} ${this.t("go_here")}</button>
              <button class="btn primary big" ?disabled=${!this._target || this._sending || !isAvailable(vac)} @click=${() => this._point(true)}>${icon(mdiBullseye, 18)} ${this.t("clean_spot")}</button>
            </div>`
        : nothing}
      <div class="actions" style="flex-wrap:nowrap">
        ${actions.main.service === "pause"
          ? html`<button class="btn primary big" ?disabled=${!actions.main.enabled} @click=${() => this._call("pause")}>${icon(mdiPause)} ${this.t("pause")}</button>`
          : html`<button class="btn primary big" ?disabled=${!ready || !actions.main.enabled || this._sending} @click=${this._start}>${icon(mdiPlay)} ${startLabel}</button>`}
        <button class="btn icon-only" title=${this.t("stop")} aria-label=${this.t("stop")} ?disabled=${!actions.stop.enabled} @click=${() => this._call("stop")}>${icon(mdiStop)}</button>
        ${actions.dock.visible
          ? html`<button class="btn icon-only" title=${this.t("dock")} aria-label=${this.t("dock")} ?disabled=${!actions.dock.enabled} @click=${() => this._call("return_to_base")}>
              ${icon(mdiHomeImportOutline)}
            </button>`
          : nothing}
      </div>
      </div>
      ${this._renderSettings(settings, repeats !== nothing)}
      ${this._renderShortcuts() !== nothing ? html`<div class="block">${this._renderShortcuts()}</div>` : nothing}
      <div class="block">${this._renderRemote()}</div>
    `;
  }

  static styles = sectionStyles;
}
