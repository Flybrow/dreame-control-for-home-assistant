// <dc-care-card> : alertes d'entretien (consommables, station).

import { LitElement, css, html } from "lit";
import { property } from "lit/decorators.js";
import { customElement } from "../custom-element";
import { isOffline, type DeviceInfo } from "../api";
import type { HomeAssistant } from "../ha-types";
import { localize, type StringKey } from "../i18n";
import { icon, mdiAlertCircle, mdiCheckCircle, mdiChevronRight, mdiWrench } from "../icons";
import { wearThreshold } from "./format";
import { entityLabel } from "./entity-controls";
import { stationAlerts } from "./station-rules";
import type { Section } from "./sections";
import { cardStyles, openSection } from "./overview-shared";

// --- Entretien -----------------------------------------------------------------

@customElement("dc-care-card")
export class DcCareCard extends LitElement {
  @property({ attribute: false }) hass?: HomeAssistant;
  @property({ attribute: false }) device?: DeviceInfo;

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
    const threshold = wearThreshold(this.device);
    for (const [key, id] of Object.entries(sensors)) {
      if (!key.endsWith("_left") || key.endsWith("_time_left")) continue;
      const s = this.hass?.states[id];
      const value = Number(s?.state);
      if (s?.attributes.unit_of_measurement === "%" && !Number.isNaN(value) && value <= threshold) {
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
