// Annonce une nouvelle version de l'interface : après une mise à jour de
// l'intégration, une page déjà ouverte garde l'ancien code jusqu'au rechargement.
// On compare l'empreinte (ETag) du bundle servi à celle du chargement, tant qu'un de nos
// éléments est affiché et que la page est visible.

import { html, render } from "lit";
import type { HomeAssistant } from "./ha-types";
import { localize } from "./i18n";
import { icon, mdiClose } from "./icons";

const BUNDLE_URL = "/dreame_control_static/dreame-control.js";
/** Vérification périodique (ms), en plus du retour sur la page et de la reconnexion. */
const CHECK_EVERY = 5 * 60 * 1000;
/** Après une reconnexion : le temps que Home Assistant serve les nouveaux fichiers (ms). */
const AFTER_READY = 5000;

let noted = false;
/** Empreinte au chargement : pas encore lue (`undefined`), illisible (`null`). */
let loaded: string | null | undefined;
/** Mise à jour annoncée : plus rien à surveiller jusqu'au rechargement de la page. */
let announced = false;

/** Éléments affichés (panneau, cartes) : la surveillance s'arrête avec le dernier. */
const viewers = new Set<object>();
let current: HomeAssistant | undefined;
let connection: HomeAssistant["connection"] | undefined;
let timer: number | undefined;

/** ETag du bundle servi, sans télécharger le fichier : demandé à chaque page de HA. */
const bundleTag = async (): Promise<string | null> => {
  const res = await fetch(BUNDLE_URL, { method: "HEAD", cache: "no-cache" });
  // Page d'erreur (Home Assistant en redémarrage, proxy) : son empreinte n'est pas celle du bundle.
  return res.ok ? res.headers.get("etag") : null;
};

/** Bandeau posé sur la page : il reste en place d'un tableau de bord à l'autre. */
const showToast = (hass: HomeAssistant): void => {
  const toast = document.createElement("div");
  toast.setAttribute("role", "status");
  toast.style.cssText = [
    "position:fixed",
    "left:50%",
    "bottom:24px",
    "transform:translateX(-50%)",
    "z-index:10000",
    "display:flex",
    "align-items:center",
    "gap:8px",
    "padding:10px 10px 10px 18px",
    "border-radius:12px",
    "font:14px/1.4 var(--paper-font-body1_-_font-family, Roboto, sans-serif)",
    "color:var(--text-primary-color, #fff)",
    "background:var(--secondary-background-color-dark, #323232)",
    "box-shadow:0 4px 16px rgba(0,0,0,.35)",
  ].join(";");
  const button = "display:flex;border:none;border-radius:8px;font:inherit;font-weight:500;cursor:pointer;color:inherit;";
  render(
    html`<span>${localize(hass, "update_available")}</span>
      <button style="${button}margin-left:8px;padding:8px 14px;background:var(--primary-color,#03a9f4)" @click=${() => location.reload()}>
        ${localize(hass, "reload")}
      </button>
      <button style="${button}padding:8px;background:none" aria-label=${localize(hass, "close")} title=${localize(hass, "close")} @click=${() => toast.remove()}>
        ${icon(mdiClose, 18)}
      </button>`,
    toast,
  );
  document.body.append(toast);
};

/**
 * Note l'empreinte du bundle au chargement de la page (point d'entrée). Lue seulement au premier
 * affichage d'un élément, ce serait déjà celle de la nouvelle version si la mise à jour a eu lieu
 * entre-temps, et l'ancien code resterait affiché sans rien annoncer.
 */
export const noteLoadedTag = (): void => {
  if (noted) return;
  noted = true;
  bundleTag()
    .catch(() => null)
    .then((tag) => (loaded = tag));
};

/**
 * Comparaison d'une empreinte relue avec celle du chargement. Si la première lecture a
 * échoué (page ouverte pendant un redémarrage de HA), l'empreinte relue devient celle du
 * chargement, sans annoncer de mise à jour (sinon plus aucune ne serait jamais annoncée).
 */
export const compareTag = (loadedTag: string | null, tag: string | null): { loaded: string | null; update: boolean } => {
  if (!tag) return { loaded: loadedTag, update: false };
  if (!loadedTag) return { loaded: tag, update: false };
  return { loaded: loadedTag, update: tag !== loadedTag };
};

const check = async (): Promise<void> => {
  if (!viewers.size || document.hidden) return;
  try {
    const tag = await bundleTag();
    const result = compareTag(loaded ?? null, tag);
    loaded = result.loaded;
    if (!result.update || announced) return;
    announced = true;
    stop();
    showToast(current!);
  } catch {
    // HA injoignable (redémarrage) : nouvel essai à la prochaine occasion.
  }
};

const onReady = () => window.setTimeout(check, AFTER_READY);

/** Vérification périodique, seulement quand la page est visible. */
const onVisibility = () => {
  window.clearInterval(timer);
  if (document.hidden) return;
  timer = window.setInterval(check, CHECK_EVERY);
  // Retour sur la page, ou affichage après un moment : une mise à jour a pu avoir lieu avant.
  if (loaded === undefined) noteLoadedTag();
  else check();
};

const stop = () => {
  viewers.clear();
  window.clearInterval(timer);
  document.removeEventListener("visibilitychange", onVisibility);
  connection?.removeEventListener("ready", onReady);
};

/** Un de nos éléments est affiché (appelé à chaque rendu du panneau et des cartes). */
export const watchUpdates = (viewer: object, hass: HomeAssistant): void => {
  current = hass;
  if (announced || viewers.has(viewer)) return;
  viewers.add(viewer);
  if (viewers.size > 1) return;
  connection = hass.connection;
  connection.addEventListener("ready", onReady);
  document.addEventListener("visibilitychange", onVisibility);
  onVisibility();
};

/** Élément retiré de la page : la surveillance s'arrête avec le dernier. */
export const unwatchUpdates = (viewer: object): void => {
  if (viewers.delete(viewer) && !viewers.size) stop();
};
