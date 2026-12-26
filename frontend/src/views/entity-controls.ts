// Contrôle générique d'une entité de réglage (switch, select, number, time, button).
// Les libellés et valeurs viennent des traductions de l'intégration (HA).

import { html, nothing } from "lit";
import type { DeviceInfo } from "../api";
import type { HassEntity, HomeAssistant } from "../ha-types";
import { renderSegmented, renderSwitch } from "./widgets";

/**
 * Refus de HA : le champ reprend la valeur réelle (Lit ne réécrit pas une valeur
 * inchangée, le select ou le curseur garderait sinon la valeur refusée).
 */
const revertOnError = (e: Event, actual: string, call: Promise<unknown>): void => {
  const el = e.target as HTMLInputElement | HTMLSelectElement;
  call.catch(() => {
    el.value = actual;
  });
};

/** Refus d'une action : Home Assistant l'affiche déjà ; pas de rejet non géré en plus. */
const quiet = (call: Promise<unknown>): void => {
  call.catch(() => undefined);
};

/** Noms de l'appareil qui peuvent préfixer ceux de ses entités. */
export type DeviceNames = Pick<DeviceInfo, "name" | "device_name">;

/**
 * Libellé d'une entité sans le nom de l'appareil en préfixe : celui de l'appareil dans HA (renommé
 * par l'utilisateur, il préfixe les noms des entités) ou le titre de l'intégration.
 */
export const entityLabel = (obj: HassEntity, device?: DeviceNames): string => {
  const name: string = obj.attributes.friendly_name ?? obj.entity_id;
  for (const prefix of [device?.device_name, device?.name]) {
    if (!prefix || !name.startsWith(`${prefix} `)) continue;
    const rest = name.slice(prefix.length + 1);
    return rest.charAt(0).toUpperCase() + rest.slice(1);
  }
  return name;
};

/** Entité utilisable : disponible, et pour une liste, au moins deux choix. */
export const isUsable = (obj?: HassEntity): obj is HassEntity =>
  !!obj && obj.state !== "unavailable" && !(Array.isArray(obj.attributes.options) && obj.attributes.options.length < 2);

const format = (hass: HomeAssistant, obj: HassEntity, state?: string) =>
  hass.formatEntityState?.(obj, state) ?? state ?? obj.state;

/** Seuil au-delà duquel une liste de choix passe en menu déroulant. */
const MAX_SEGMENTS = 4;

export const renderEntityControl = (
  hass: HomeAssistant,
  obj: HassEntity,
  label: string,
  confirmText?: (label: string) => string,
) => {
  const domain = obj.entity_id.split(".")[0];
  const id = obj.entity_id;
  switch (domain) {
    case "switch":
      return html`<div class="item">
        <div class="grow title">${label}</div>
        ${renderSwitch(obj.state === "on", () => quiet(hass.callService("switch", "toggle", { entity_id: id })), label)}
      </div>`;
    case "select": {
      const options: string[] = obj.attributes.options ?? [];
      const pick = (option: string) => hass.callService("select", "select_option", { entity_id: id, option });
      if (options.length <= MAX_SEGMENTS) {
        return html`<div class="row">
          <span class="row-label">${label}</span>
          ${renderSegmented(
            options.map((o) => ({ value: o, label: format(hass, obj, o) })),
            obj.state,
            (o) => quiet(pick(o)),
            label,
          )}
        </div>`;
      }
      return html`<div class="item">
        <div class="grow title">${label}</div>
        <select aria-label=${label} @change=${(e: Event) => revertOnError(e, obj.state, pick((e.target as HTMLSelectElement).value))}>
          ${
            // État inconnu ou hors des options : sans option vide, la première paraîtrait
            // choisie et la sélectionner ne changerait rien.
            options.includes(obj.state) ? nothing : html`<option value="" disabled selected>—</option>`
          }
          ${
            // Propriété, pas attribut : le navigateur ignore celui d'une option déjà choisie à la main.
            options.map((o) => html`<option value=${o} .selected=${obj.state === o}>${format(hass, obj, o)}</option>`)
          }
        </select>
      </div>`;
    }
    case "number": {
      const a = obj.attributes;
      const unit = a.unit_of_measurement ? ` ${a.unit_of_measurement}` : "";
      return html`<div class="row">
        <span class="row-label">${label} · <b>${obj.state}${unit}</b></span>
        <input
          type="range"
          min=${a.min ?? 0}
          max=${a.max ?? 100}
          step=${a.step ?? 1}
          aria-label=${label}
          .value=${obj.state}
          @change=${(e: Event) =>
            revertOnError(e, obj.state, hass.callService("number", "set_value", { entity_id: id, value: Number((e.target as HTMLInputElement).value) }))}
        />
      </div>`;
    }
    case "time":
      return html`<div class="item">
        <div class="grow title">${label}</div>
        <input
          type="time"
          aria-label=${label}
          .value=${obj.state.slice(0, 5)}
          @change=${(e: Event) =>
            revertOnError(e, obj.state.slice(0, 5), hass.callService("time", "set_value", { entity_id: id, time: `${(e.target as HTMLInputElement).value}:00` }))}
        />
      </div>`;
    case "button":
      return html`<button
        class="btn outline"
        @click=${() => {
          if (!confirmText || confirm(confirmText(label))) quiet(hass.callService("button", "press", { entity_id: id }));
        }}
      >
        ${label}
      </button>`;
    default:
      return nothing;
  }
};
