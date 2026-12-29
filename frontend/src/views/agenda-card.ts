// <dc-agenda-card> : prochain nettoyage programmé et dernier nettoyage.

import { html } from "lit";
import { property } from "lit/decorators.js";
import { customElement } from "../custom-element";
import { type DeviceInfo, entityOf, isAdmin, isOffline } from "../api";
import { icon, mdiCalendarClock, mdiChevronRight, mdiHistoryTab } from "../icons";
import { DcElement } from "./dc-element";
import { formatDateTime } from "./format";
import { historyEntries } from "./history-data";
import { cardStyles, openSection } from "./overview-shared";

@customElement("dc-agenda-card")
export class DcAgendaCard extends DcElement {
  @property({ attribute: false }) device?: DeviceInfo;

  /**
   * Prochain départ calculé par le serveur (capteur « Prochain nettoyage ») : programmations de
   * Home Assistant et du robot, même pour qui n'a pas le droit de lire les automatisations.
   */
  private _next(): string {
    const id = this.device && entityOf(this.device, "sensor", "next_cleaning");
    const sensor = id ? this.hass?.states[id] : undefined;
    const date = new Date(sensor?.state ?? "");
    if (sensor && !Number.isNaN(date.getTime())) {
      const name = sensor.attributes.schedule || this.t("edit_robot_schedule");
      return `${formatDateTime(this.hass, date, { weekday: "long", hour: "2-digit", minute: "2-digit" })} · ${name}`;
    }
    // Robot injoignable ou capteur désactivé : les programmations sont inconnues, pas absentes.
    if (isOffline(this.hass, this.device)) return this.t("error_offline");
    return this.t(!sensor || sensor.state === "unavailable" ? "next_clean_unknown" : "none");
  }

  private _last(): string {
    const last = historyEntries(this.hass, this.device)[0];
    if (!last) return this.t(isOffline(this.hass, this.device) ? "error_offline" : "none");
    return `${formatDateTime(this.hass, last.timestamp, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })} · ${last.area} · ${last.duration}`;
  }

  render() {
    const next = html`${icon(mdiCalendarClock)}
      <div class="grow">
        <div class="label">${this.t("next_clean")}</div>
        <div class="value">${this._next()}</div>
      </div>`;
    return html`
      <h3>${this.t("agenda")}</h3>
      ${isAdmin(this.hass)
        ? html`<button class="row" @click=${() => openSection(this, "schedules")}>${next} ${icon(mdiChevronRight)}</button>`
        : // Pas d'onglet Planning pour un non-administrateur : la ligne n'ouvre rien.
          html`<div class="row">${next}</div>`}
      <button class="row" @click=${() => openSection(this, "history")}>
        ${icon(mdiHistoryTab)}
        <div class="grow">
          <div class="label">${this.t("last_clean")}</div>
          <div class="value">${this._last()}</div>
        </div>
        ${icon(mdiChevronRight)}
      </button>
    `;
  }

  static styles = cardStyles;
}

declare global {
  interface HTMLElementTagNameMap {
    "dc-agenda-card": DcAgendaCard;
  }
}
