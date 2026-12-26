// <dc-care-card> : alertes d'entretien (consommables, station).

import { LitElement, css, html } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { isOffline, wearThreshold, WEAR_THRESHOLD_CHANGED, type DeviceInfo } from "../api";
import type { HomeAssistant } from "../ha-types";
import { localize, type StringKey } from "../i18n";
import { icon, mdiAlertCircle, mdiCheckCircle, mdiChevronRight, mdiWrench } from "../icons";
import { WEAR_THRESHOLD } from "./format";
import { entityLabel } from "./entity-controls";
import { stationAlerts } from "./station-rules";
import type { Section } from "./sections";
import { cardStyles, openSection } from "./overview-shared";

// --- Entretien -----------------------------------------------------------------

@customElement("dc-care-card")
export class DcCareCard extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ attribute: false }) device?: DeviceInfo;
  /** Seuil réglé dans les notifications (sinon celui par défaut). */
  @state() private _threshold = WEAR_THRESHOLD;
  private _thresholdFor?: string;

  /** Seuil modifié dans les notifications : relu sans attendre un nouvel affichage. */
  private _onThreshold = (ev: Event) => {
    if ((ev as CustomEvent<string>).detail !== this.device?.entry_id) return;
    this._thresholdFor = undefined;
    this.requestUpdate();
  };

  connectedCallback(): void {
    super.connectedCallback();
    window.addEventListener(WEAR_THRESHOLD_CHANGED, this._onThreshold);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener(WEAR_THRESHOLD_CHANGED, this._onThreshold);
  }

  protected willUpdate(): void {
    const entry = this.device?.entry_id;
    if (this.hass && entry && entry !== this._thresholdFor) {
      this._thresholdFor = entry;
      wearThreshold(this.hass, entry).then((v) => {
        if (this._thresholdFor === entry) this._threshold = v ?? WEAR_THRESHOLD;
      });
    }
  }

  private _alerts(): Array<{ text: string; error: boolean; section?: Section }> {
    const sensors = this.device?.entities.sensor ?? {};
    const alerts: Array<{ text: string; error: boolean; section?: Section }> = [];
    const error = sensors.error ? this.hass?.states[sensors.error] : undefined;
    if (error && !["no_error", "unavailable", "unknown"].includes(error.state)) {
      alerts.push({ text: this.hass?.formatEntityState?.(error) ?? error.state, error: true });
    }
    // Station : réservoir vide ou plein, sac à vérifier, détergent bas (modèles équipés).
    const refill = this.device?.entities.switch?.auto_water_refilling;
    const autoRefill = !!refill && this.hass?.states[refill]?.state === "on";
    for (const id of stationAlerts(sensors, (entityId) => this.hass?.states[entityId]?.state, autoRefill)) {
      const s = this.hass!.states[id];
      const name = entityLabel(s, this.device);
      alerts.push({ text: `${name} · ${this.hass?.formatEntityState?.(s) ?? s.state}`, error: false, section: "settings" });
    }
    for (const [key, id] of Object.entries(sensors)) {
      if (!key.endsWith("_left") || key.endsWith("_time_left")) continue;
      const s = this.hass?.states[id];
      const value = Number(s?.state);
      if (s?.attributes.unit_of_measurement === "%" && !Number.isNaN(value) && value <= this._threshold) {
        alerts.push({ text: `${entityLabel(s, this.device)} · ${value} %`, error: false });
      }
    }
    return alerts;
  }

  render() {
    const t = (k: StringKey) => localize(this.hass, k);
    const alerts = this._alerts();
    const offline = isOffline(this.hass, this.device);
    return html`
      <h3>${t("section_maintenance")}</h3>
      ${alerts.length
        ? alerts.map(
            (a) => html`<button class="row" @click=${() => openSection(this, a.section ?? (a.error ? "clean" : "maintenance"))}>
              <span class=${a.error ? "err" : "warn"}>${icon(a.error ? mdiAlertCircle : mdiWrench)}</span>
              <div class="grow value">${a.text}</div>
              ${icon(mdiChevronRight)}
            </button>`,
          )
        : html`<button class="row" @click=${() => openSection(this, "maintenance")}>
            <span class=${offline ? "" : "ok"}>${icon(offline ? mdiAlertCircle : mdiCheckCircle)}</span>
            <div class="grow value">${t(offline ? "error_offline" : "all_good")}</div>
            ${icon(mdiChevronRight)}
          </button>`}
    `;
  }

  static styles = [
    cardStyles,
    css`
      .ok .icon {
        color: var(--success-color, #43a047);
      }
      .warn .icon {
        color: var(--warning-color, #ffa600);
      }
      .err .icon {
        color: var(--error-color, #db4437);
      }
    `,
  ];
}

declare global {
  interface HTMLElementTagNameMap {
    "dc-care-card": DcCareCard;
  }
}
