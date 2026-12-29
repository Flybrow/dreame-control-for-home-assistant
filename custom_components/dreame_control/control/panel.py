"""Service du bundle JS, panneau latéral et carte Lovelace."""

from __future__ import annotations

import hashlib
import re

from aiohttp import web

from homeassistant.components import frontend, panel_custom
from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, callback

from ..const import DOMAIN, LOGGER
from .const import (
    BUNDLE_NAME,
    PANEL_COMPONENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    STATIC_URL,
    WWW_DIR,
)

DATA_MODULE_URL = f"{DOMAIN}_module_url"
# Présent : interface chargée par les pages ; vrai : panneau latéral inscrit.
DATA_PANEL_SHOWN = f"{DOMAIN}_panel_shown"


def _bundle_hash() -> str:
    """Empreinte du bundle : force le navigateur à recharger après une mise à jour."""
    path = WWW_DIR / BUNDLE_NAME
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


class BundleView(HomeAssistantView):
    """Sert le bundle avec « no-cache » : le navigateur revalide à chaque chargement,
    une mise à jour de l'interface ne demande donc ni redémarrage ni vidage de cache.

    Adresse chargée par HA : /dreame_control_static/<empreinte>/dreame-control.js. Les
    morceaux à la demande l'importent par une adresse relative (../dreame-control.js) :
    l'empreinte dans le chemin (et non en paramètre) garantit la même adresse, donc un seul
    chargement du module. L'adresse sans empreinte reste servie (vérification des mises à jour).
    """

    url = f"{STATIC_URL}/{BUNDLE_NAME}"
    extra_urls = [f"{STATIC_URL}/{{version:[0-9a-z]+}}/{BUNDLE_NAME}"]
    name = "dreame_control:bundle"
    requires_auth = False

    async def get(self, request: web.Request, version: str | None = None) -> web.FileResponse:
        return web.FileResponse(WWW_DIR / BUNDLE_NAME, headers={"Cache-Control": "no-cache"})

    async def head(self, request: web.Request, version: str | None = None) -> web.FileResponse:
        """En-têtes seuls : l'interface y lit l'empreinte (ETag) sans télécharger le fichier."""
        return await self.get(request, version)


CHUNK_NAME = re.compile(r"[A-Za-z0-9_-]+\.js")


class ChunkView(HomeAssistantView):
    """Morceaux chargés à la demande (langues, onglets rares) : nom = empreinte du contenu,
    mis en cache sans limite. Après une mise à jour, les anciens n'existent plus (404) :
    l'interface propose alors de recharger la page."""

    url = f"{STATIC_URL}/chunks/{{name}}"
    extra_urls = [f"{STATIC_URL}/{{version:[0-9a-z]+}}/chunks/{{name}}"]
    name = "dreame_control:chunk"
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def get(self, request: web.Request, name: str, version: str | None = None) -> web.StreamResponse:
        # Nom strict (pas de chemin) : seuls les fichiers du dossier des morceaux sont servis.
        path = WWW_DIR / "chunks" / name
        if not CHUNK_NAME.fullmatch(name) or not await self._hass.async_add_executor_job(path.is_file):
            # Pas de mise en cache d'une absence (fichier d'une autre version).
            return web.Response(status=404, headers={"Cache-Control": "no-store"})
        return web.FileResponse(path, headers={"Cache-Control": "public, max-age=31536000, immutable"})


async def async_setup_panel(hass: HomeAssistant) -> None:
    """Fichiers de l'interface servis (une seule fois : HA ne sait pas retirer une vue). Ils ne sont
    chargés par les pages, et le panneau n'apparaît, qu'avec un appareil (async_show_panel)."""
    version = await hass.async_add_executor_job(_bundle_hash)
    hass.http.register_view(BundleView())
    hass.http.register_view(ChunkView(hass))
    hass.data[DATA_MODULE_URL] = f"{STATIC_URL}/{version}/{BUNDLE_NAME}"


async def async_show_panel(hass: HomeAssistant) -> None:
    """Panneau latéral « Dreame Control » et carte Lovelace : le même bundle définit les deux, chargé
    sur toutes les pages. Sans effet s'ils sont déjà là."""
    if DATA_PANEL_SHOWN in hass.data or DATA_MODULE_URL not in hass.data:
        return
    hass.data[DATA_PANEL_SHOWN] = False
    add_extra_js_url(hass, hass.data[DATA_MODULE_URL])
    try:
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_COMPONENT,
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            module_url=hass.data[DATA_MODULE_URL],
            embed_iframe=False,
            require_admin=False,
        )
    except ValueError as err:
        # Adresse déjà prise par un tableau de bord de l'utilisateur : il est gardé. Le robot, ses
        # entités et la carte Lovelace restent utilisables.
        LOGGER.error(
            "Dreame Control : panneau latéral non ajouté, un tableau de bord utilise déjà l'adresse « %s » (%s). "
            "Changez l'adresse de ce tableau de bord, puis redémarrez Home Assistant",
            PANEL_URL_PATH,
            err,
        )
        return
    # Seulement une fois inscrit : async_hide_panel ne retire que ce panneau.
    hass.data[DATA_PANEL_SHOWN] = True
    LOGGER.debug("Dreame Control : panneau inscrit (%s)", hass.data[DATA_MODULE_URL])


@callback
def async_hide_panel(hass: HomeAssistant) -> None:
    """Plus aucun appareil (supprimé ou désactivé) : plus d'entrée vide dans la barre latérale, ni de
    script chargé sur les pages. Sans effet s'ils n'y sont pas."""
    if DATA_PANEL_SHOWN not in hass.data:
        return
    remove_extra_js_url(hass, hass.data[DATA_MODULE_URL])
    if hass.data.pop(DATA_PANEL_SHOWN):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
