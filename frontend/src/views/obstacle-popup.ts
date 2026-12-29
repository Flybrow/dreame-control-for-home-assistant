// Fenêtre d'un obstacle touché sur la carte : photo (caméra de carte de l'intégration) et
// « Ignorer » (fausse détection). L'obstacle ouvert reste à la vue
// (focus, fermeture au changement d'étage ou de robot) ; la fenêtre garde son propre état.

import { html, nothing, type ReactiveControllerHost } from "lit";
import { callDreame, errorText, isAdmin, type DeviceInfo } from "../api";
import type { HassEntity, HomeAssistant } from "../ha-types";
import type { StringKey } from "../i18n";
import { icon, mdiClose, mdiEye, mdiEyeOff } from "../icons";
import type { Obstacle } from "../map/model";
import { isOpenObstacle, obstacleView, type ObstacleView } from "../map/obstacle-rules";
import { obstacleName } from "./obstacles";
import { isAvailable } from "./vacuum-actions";

/** Ce que la vue prête à la fenêtre. */
interface ObstacleHost extends ReactiveControllerHost {
  readonly hass?: HomeAssistant;
  readonly device?: DeviceInfo;
}

interface ObstacleDeps {
  t(key: StringKey, vars?: Record<string, string | number>): string;
  vacuum(): HassEntity | undefined;
  /** Obstacle ouvert (état de la vue). */
  current(): Obstacle | undefined;
  close(): void;
}

/** Jeton des images de la caméra. Indisponible (robot pas encore situé sur la carte), elle ne garde
 * que l'adresse de sa propre image : il y est aussi. */
function imageToken(camera: HassEntity | undefined): string | null {
  const { access_token: token, entity_picture: picture } = camera?.attributes ?? {};
  return token ?? new URLSearchParams(String(picture ?? "").split("?")[1]).get("token");
}

export class ObstaclePopup {
  /** Envoi de « Ignorer » en cours. */
  private _busy = false;
  /** La photo de l'obstacle ouvert n'a pas pu être chargée : message « pas de photo ». */
  private _broken = false;
  /** L'obstacle ouvert a été touché sur une carte d'aperçu (pas la carte en direct). */
  private _fromPreview = false;
  private _error?: string;

  constructor(
    private readonly _host: ObstacleHost,
    private readonly _deps: ObstacleDeps,
  ) {}

  /** Obstacle touché : sa fenêtre repart de zéro (photo, erreur). */
  opened(fromPreview: boolean): void {
    this._fromPreview = fromPreview;
    this._error = undefined;
    // Chaque ouverture redonne sa chance à la photo (une ancienne erreur ne compte plus).
    this._broken = false;
    this._host.requestUpdate();
  }

  /** Photo d'un obstacle (servie par la caméra de carte de l'intégration). */
  render(o: Obstacle) {
    const hass = this._host.hass;
    const device = this._host.device;
    const view = obstacleView(o, {
      preview: this._fromPreview,
      aiDetection: !!device?.capabilities?.ai_detection,
      admin: isAdmin(hass),
    });
    const cams = device?.entities.camera ?? {};
    const camera = cams.map_map ?? Object.entries(cams).find(([k]) => !k.includes("data"))?.[1];
    const token = camera ? imageToken(hass?.states[camera]) : null;
    const src = camera && token && view.photo ? `/api/dreame_control/camera_map_obstacle_proxy/${camera}?token=${token}&index=${o.key}` : undefined;
    const name = obstacleName(hass, o.type);
    return html`<div class="popup" role="dialog" aria-label=${name} @keydown=${this._key}>
      <div class="popup-head">
        <b>${name}</b>
        <button class="banner-close" aria-label=${this._deps.t("close")} title=${this._deps.t("close")} @click=${() => this._deps.close()}>
          ${icon(mdiClose, 16)}
        </button>
      </div>
      ${src && !this._broken
        ? html`<img
            src=${src}
            alt=${name}
            @error=${() => {
              this._broken = true;
              this._host.requestUpdate();
            }}
          />`
        : html`<div class="chip">${this._deps.t("no_photo")}</div>`}
      ${this._renderIgnore(o, view)}
    </div>`;
  }

  /** Échap ferme la fenêtre de l'obstacle. */
  private _key = (ev: KeyboardEvent) => {
    if (ev.key !== "Escape") return;
    ev.preventDefault();
    ev.stopPropagation();
    this._deps.close();
  };

  /** Fausse détection : l'obstacle peut être ignoré (ou ne plus l'être) au prochain nettoyage. */
  private _renderIgnore(o: Obstacle, view: ObstacleView) {
    if (view.autoIgnored) return html`<div class="chip">${this._deps.t("obstacle_ignored_auto")}</div>`;
    if (!view.ignore) return nothing;
    const ignored = o.ignoreStatus === 1;
    return html`<button class="obstacle-ignore" ?disabled=${!isAvailable(this._deps.vacuum()) || this._busy} @click=${() => this._toggleIgnore(o, !ignored)}>
        ${icon(ignored ? mdiEye : mdiEyeOff, 16)} ${this._deps.t(ignored ? "obstacle_unignore" : "obstacle_ignore")}
      </button>
      ${this._error ? html`<div class="chip error">${this._error}</div>` : nothing}`;
  }

  private async _toggleIgnore(o: Obstacle, ignored: boolean): Promise<void> {
    const vac = this._deps.vacuum();
    const hass = this._host.hass;
    if (!vac || !hass) return;
    this._busy = true;
    this._error = undefined;
    this._host.requestUpdate();
    try {
      await callDreame(hass, "vacuum_set_obstacle_ignore", vac.entity_id, { x: o.x, y: o.y, obstacle_ignored: ignored });
      // Fermée seulement si c'est toujours cet obstacle (un autre a pu être ouvert entre-temps).
      if (isOpenObstacle(this._deps.current(), o)) this._deps.close();
    } catch (err) {
      // Erreur affichée seulement dans la fenêtre de cet obstacle (pas dans celle d'un autre).
      if (isOpenObstacle(this._deps.current(), o)) this._error = errorText(err, hass);
    } finally {
      this._busy = false;
      this._host.requestUpdate();
    }
  }
}
