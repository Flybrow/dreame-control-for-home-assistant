// Outil « Zones de nettoyage » de l'éditeur : zones nommées gardées par HA (bouton, action,
// Assist, programmations), nom demandé à la création, unique, affichable sur la carte. Celles
// d'autres cartes sont listées aussi : une carte remplacée ne se rouvre plus, et ses zones
// garderaient sinon pour toujours leur nom et leur bouton.
// Contrôleur de la section : les formes restent à la section (enregistrées avec les autres).

import { html, nothing, type ReactiveController, type ReactiveControllerHost } from "lit";
import type { StringKey } from "../i18n";
import { icon, mdiDelete, mdiEye, mdiEyeOff, mdiPlus } from "../icons";
import { MAX_ZONE_NAME, type ZoneElsewhere, zoneKey } from "../map/local-map";
import { rectAround, type Shape } from "../map/shapes";

export interface CleaningZonesDeps {
  t(key: StringKey, vars?: Record<string, string | number>): string;
  /** Formes de l'étage en cours d'édition (toutes sortes). */
  shapes(): Shape[];
  /** Formes modifiées : la section les garde et note la modification. */
  setShapes(shapes: Shape[]): void;
  /** Zones gardées pour d'autres cartes, et nom d'une carte (si le robot l'a encore). */
  elsewhere(): ZoneElsewhere[];
  mapName(floor: number): string | undefined;
  /** Supprime une de ces zones de HA (avec son bouton), tout de suite. */
  removeElsewhere(item: ZoneElsewhere): void;
  busy(): boolean;
  /** Centre de la vue de la carte (mm), où la zone est créée. */
  center(): [number, number] | undefined;
  /** Enregistrer / annuler / historique, communs aux outils des zones. */
  saveRow(): unknown;
}

export class CleaningZonesTool implements ReactiveController {
  /** Nom proposé pour la prochaine zone. */
  private _name = "";

  constructor(
    private readonly _host: ReactiveControllerHost,
    private readonly _deps: CleaningZonesDeps,
  ) {
    _host.addController(this);
  }

  hostConnected(): void {}

  private _setName(name: string): void {
    this._name = name;
    this._host.requestUpdate();
  }

  /** Nouvelle zone au centre de la vue, avec le nom saisi (s'il convient). */
  add(): void {
    const center = this._deps.center();
    if (!center) return;
    const name = this._name.trim();
    if (this._nameProblem(name)) return;
    // Identifiant de la forme = celui de la zone (bouton HA) : lettres et chiffres seulement.
    this._deps.setShapes([...this._deps.shapes(), { ...rectAround(center[0], center[1], 1200, "cleaning-zone"), label: name, meta: { angle: 0, show: 0 } }]);
    this._setName("");
  }

  /** Problème d'un nom de zone : vide, ou déjà pris par une autre zone (même règle que le
   *  serveur : toutes les cartes). */
  private _nameProblem(name: string, except?: string): StringKey | undefined {
    const key = zoneKey(name);
    if (!key) return "zone_name_empty";
    const taken =
      this._deps.shapes().some((s) => s.style === "cleaning-zone" && s.id !== except && zoneKey(s.label ?? "") === key) ||
      this._deps.elsewhere().some(({ zone }) => zoneKey(zone.name) === key);
    return taken ? "zone_name_taken" : undefined;
  }

  /** Premier nom de zone à corriger. */
  problem(): StringKey | undefined {
    return this._deps
      .shapes()
      .filter((s) => s.style === "cleaning-zone")
      .map((z) => this._nameProblem(z.label ?? "", z.id))
      .find(Boolean);
  }

  private _update(id: string, change: Partial<Shape>): void {
    this._deps.setShapes(this._deps.shapes().map((s) => (s.id === id ? { ...s, ...change, meta: { ...s.meta, ...change.meta } } : s)));
  }

  render() {
    const t = this._deps.t;
    const zones = this._deps.shapes().filter((s) => s.style === "cleaning-zone");
    const typed = this._name.trim();
    const newProblem = typed ? this._nameProblem(typed) : undefined;
    return html`
      <div class="hint">${t("cleaning_zone_hint")}</div>
      <div class="actions" style="align-items:center">
        <input
          type="text"
          style="flex:1;min-width:0"
          maxlength=${MAX_ZONE_NAME}
          aria-label=${t("zone_name")}
          placeholder=${t("zone_name")}
          .value=${this._name}
          @input=${(e: Event) => this._setName((e.target as HTMLInputElement).value)}
          @keydown=${(e: KeyboardEvent) => e.key === "Enter" && this.add()}
        />
        <button class="btn outline" ?disabled=${!typed || !!newProblem} @click=${() => this.add()}>${icon(mdiPlus, 18)} ${t("add_cleaning_zone")}</button>
      </div>
      ${newProblem ? html`<div class="hint" role="alert">${t(newProblem)}</div>` : nothing}
      ${zones.length
        ? html`<div class="list">
            ${zones.map((z) => {
              const shown = !!z.meta?.show;
              const label = t(shown ? "hide_zone_name" : "show_zone_name");
              return html`<div class="item">
                <input
                  type="text"
                  class="grow"
                  maxlength=${MAX_ZONE_NAME}
                  aria-label=${t("zone_name")}
                  .value=${z.label ?? ""}
                  @input=${(e: Event) => this._update(z.id, { label: (e.target as HTMLInputElement).value })}
                />
                <button class="btn icon-only" title=${label} aria-label=${label} aria-pressed=${shown ? "true" : "false"} @click=${() => this._update(z.id, { meta: { show: shown ? 0 : 1 } })}>
                  ${icon(shown ? mdiEye : mdiEyeOff)}
                </button>
              </div>`;
            })}
          </div>`
        : html`<div class="hint">${t("cleaning_zones_none")}</div>`}
      ${this._deps.saveRow()} ${this._renderElsewhere()}
    `;
  }

  private _renderElsewhere() {
    const items = this._deps.elsewhere();
    if (!items.length) return nothing;
    const label = this._deps.t("delete");
    return html`<div class="hint">${this._deps.t("zones_elsewhere")}</div>
      <div class="list elsewhere">
        ${items.map((item) => {
          const map = this._deps.mapName(item.floor);
          return html`<div class="item">
            <div class="grow">
              <div class="title">${item.zone.name}</div>
              ${map ? html`<div class="sub">${map}</div>` : nothing}
            </div>
            <button class="btn icon-only" title=${label} aria-label="${label} ${item.zone.name}" ?disabled=${this._deps.busy()} @click=${() => this._deps.removeElsewhere(item)}>
              ${icon(mdiDelete)}
            </button>
          </div>`;
        })}
      </div>`;
  }
}
