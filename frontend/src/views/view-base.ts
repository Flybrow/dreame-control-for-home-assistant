// Base commune des vues d'un appareil (disposition classique et disposition appli) :
// sections, couche « carte » (carte, bandeaux, boutons). Abonnement à la carte, menu
// d'appui long et chargement des onglets : map-subscription.ts, hold-menu.ts, section-loader.ts.

import { html, nothing } from "lit";
import { property, query, state } from "lit/decorators.js";
import { batteryOf, type DeviceInfo, isAdmin, type MapEvent, roomNamesFor, subscribeLocalMap, subscribeNativeMap, vacuumOf } from "../api";
import { LocalMapFeed, localFloorOf, zonesOf } from "../map/local-map";
import type { HassEntity } from "../ha-types";
import { deepActiveElement } from "../focus";
import { haptic } from "../haptics";
import { icon, mdiBattery, mdiBroom, mdiClose, mdiCrosshairsGps, mdiFloorPlan, mdiImageOutline, mdiLock, mdiLockOpenVariant, mdiTimerOutline } from "../icons";
import type { DcMapView, MapHoldDetail, MapTapDetail, RoomStates, ShapeTapDetail } from "../map/map-view";
import "../map/map-view";
import { MapModel, type Obstacle } from "../map/model";
import { NativeFeed, nativeAllowed, nativeImageFor, sameNative, type NativeImage } from "../map/native-image";
import { isDarkTheme, readPalette, themePaletteKey, type Palette, type SelectedTheme } from "../map/palette";
import { SmallerPreview } from "../map/smaller-preview";
import type { Shape } from "../map/shapes";
import "./clean-section";
import "./error-banner";
import "./maintenance-section";
import { obstacleName } from "./obstacles";
import { ObstaclePopup } from "./obstacle-popup";
import { ProgressTracker, type CleaningProgress } from "./progress";
import { DEFAULT_MAP_STATE, type MapState, type SectionBase } from "./section";
import { SECTIONS, type Section } from "./sections";
import "./temp-map-banner";
import { MapToolsMenu, readMapFlag, renderMapTools, saveMapFlag } from "./map-tools";
import { MapSubscription } from "./map-subscription";
import { isDocked, stateText } from "./vacuum-actions";
import { HoldMenu } from "./hold-menu";
import { SectionLoader } from "./section-loader";
import { renderLinesSkeleton, renderMapSkeleton } from "./skeleton";
import { openSection } from "./overview-shared";
import { DcElement } from "./dc-element";

export abstract class ViewBase extends DcElement {
  @property({ attribute: false }) device?: DeviceInfo;
  /** Onglets proposés (défaut : tous). */
  @property({ attribute: false }) tabs?: Section[];
  /** Dans une page qui défile : un doigt fait défiler, deux doigts déplacent la carte. */
  @property({ type: Boolean }) cooperative = false;

  @state() protected _model?: MapModel;
  @state() protected _error = false;
  /** Abonné depuis un moment sans aucune carte : le robot n'en a pas. */
  @state() private _noMap = false;
  /** Dernière carte reçue (pour la reconstruire, par ex. plus petite après un refus de canvas). */
  private _lastMap?: MapEvent;

  private _buildModel(ev: MapEvent): MapModel {
    return new MapModel(ev.map, roomNamesFor(ev.map, ev.names, this._vacuum), isDocked(this._vacuum));
  }

  /** Carte affichée mais plus mise à jour (réabonnement en échec, nouvel essai en cours). */
  @state() protected _stale = false;
  /** Référence stable (pas de nouveau rendu de la carte à chaque mise à jour). */
  private _obstacleNameOf = (type: number) => obstacleName(this.hass, type);
  @state() protected _palette?: Palette;
  @state() protected _section: Section = "clean";
  @state() protected _mapView?: DcMapView;
  @state() protected _obstacle?: Obstacle;
  /** Fenêtre de l'obstacle ouvert (photo, « Ignorer »). */
  private readonly _obstaclePopup = new ObstaclePopup(this, {
    t: (key, vars) => this.t(key, vars),
    vacuum: () => this._vacuum,
    current: () => this._obstacle,
    close: () => (this._obstacle = undefined),
  });
  @state() protected _locked = false;
  @state() protected _tilted = false;
  /** Carte native : image du moteur de rendu de l'intégration au lieu du dessin de Dreame Control. */
  @state() protected _native = false;
  /** Menu des boutons flottants de la carte. */
  private readonly _tools = new MapToolsMenu(
    () => this.requestUpdate(),
    () => this.renderRoot?.querySelector(".tools"),
  );
  private _nativeRef: NativeImage | null = null;
  /** Image native reçue du serveur (sans robot ni trajet) et son abonnement. */
  private readonly _nativeFeed = new NativeFeed(
    () => this.requestUpdate(),
    () => this._feed.reconnected(),
  );
  /** Ajouts gardés par HA (image de fond, zones de nettoyage), par étage. */
  private readonly _localFeed = new LocalMapFeed(() => this.requestUpdate());
  /** Nettoyage en cours : pièces terminées / en cours, surface restante. */
  @state() protected _progress?: CleaningProgress;
  /** Appui long sur la carte : son menu. */
  @state() protected _hold?: MapHoldDetail;
  private readonly _holdMenu = new HoldMenu(this, {
    t: (key, vars) => this.t(key, vars),
    vacuum: () => this._vacuum,
    current: () => this._hold,
    close: () => (this._hold = undefined),
    preview: () => this._mapState.override?.model,
    live: () => this._model,
    hasSection: (section) => this._hasSections() && this._sections.some((s) => s.id === section && (!s.admin || isAdmin(this.hass))),
    withSection: (section, action) => void this._withSection(section, action),
    mapSize: () => (this._map ? { width: this._map.clientWidth, height: this._map.clientHeight } : undefined),
  });
  private _tracker = new ProgressTracker();
  private _roomStates?: RoomStates;
  private _roomStatesKey = "";

  @query("dc-map-view") protected _map?: DcMapView;
  @query(".section") protected _sectionEl?: SectionBase;

  /** Abonnement à la carte en direct du robot affiché. */
  private readonly _feed = new MapSubscription(this, {
    entry: () => this.device?.entry_id,
    robotChanged: () => {
      const entry = this.device?.entry_id;
      this._locked = readMapFlag(entry, "lock");
      this._tilted = readMapFlag(entry, "tilt");
      this._native = readMapFlag(entry, "native");
      this._nativeFeed.clear();
      this._localFeed.clear();
      this._model = undefined;
      this._lastMap = undefined;
      // Progression du robot précédent : ni son pourcentage ni ses pièces terminées.
      this._tracker = new ProgressTracker();
      this._progress = undefined;
      this._roomStates = undefined;
      this._roomStatesKey = "";
      this._obstacle = undefined;
      this._hold = undefined;
      this._error = false;
      this._noMap = false;
      this._stale = false;
    },
    opened: (hass, entry) => {
      this._syncNative();
      this._localFeed.start((cb) => subscribeLocalMap(hass, entry, cb));
    },
    closed: (lost) => {
      this._nativeFeed.stop(lost);
      this._localFeed.stop(lost);
    },
    map: (ev) => {
      this._error = false;
      this._stale = false;
      this._lastMap = ev;
      this._model = this._buildModel(ev);
    },
    failed: () => {
      this._nativeFeed.stop();
      this._error = !this._model;
      // Une carte est déjà affichée mais n'est plus mise à jour : le dire, sans l'effacer.
      this._stale = !!this._model;
    },
    empty: () => {
      // Réabonné après un échec : ce n'est plus lui qu'il faut annoncer.
      this._error = false;
      this._noMap = true;
    },
  });
  private _themeKey = "";
  /** Section affichée : même instance tant que l'onglet et le robot ne changent pas. */
  private _sectionCache?: { key: string; el: SectionBase };


  /** Page rechargée ou fermée avec des modifications non enregistrées : le navigateur demande. */
  private _onBeforeUnload = (ev: BeforeUnloadEvent) => {
    if (!this.hasUnsaved()) return;
    ev.preventDefault();
    ev.returnValue = "";
  };

  connectedCallback(): void {
    super.connectedCallback();
    window.addEventListener("beforeunload", this._onBeforeUnload);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.removeEventListener("beforeunload", this._onBeforeUnload);
    this._tools.set(false);
  }

  protected willUpdate(changed: Map<string, unknown>): void {
    if (changed.has("_model") || changed.has("hass")) this._updateProgress();
    // Autre étage : le menu d'appui long et la fiche d'obstacle portaient sur l'ancien (numéro
    // de pièce, position) ; une action envoyée maintenant viserait le mauvais endroit.
    const previous = changed.get("_model") as MapModel | undefined;
    if (previous && this._model && previous.floorId !== this._model.floorId) {
      this._hold = undefined;
      this._obstacle = undefined;
    }
    if (changed.has("device")) {
      this._feed.subscribe();
      // Même robot, caméra de carte apparue ou retirée : l'image native suit.
      this._syncNative();
    }
    else if (changed.has("hass") && !this._feed.active && !this._feed.retrying) this._feed.subscribe();
    if (changed.has("hass") && this.hass) {
      const themes = this.hass.themes as { darkMode?: boolean; theme?: string } | undefined;
      const selected = (this.hass as { selectedTheme?: SelectedTheme }).selectedTheme;
      const key = themePaletteKey(themes, selected);
      if (key !== this._themeKey) {
        this._themeKey = key;
        const dark = isDarkTheme(this, !!themes?.darkMode);
        this._palette = readPalette(this, dark);
        // Champs du navigateur (icône d'horloge, listes ouvertes) : même thème que le texte, jamais
        // le réglage de l'ordinateur, que HA leur laisse suivre avec certains thèmes personnalisés.
        this.style.colorScheme = dark ? "dark" : "light";
      }
    }
  }

  protected updated(changed: Map<string, unknown>): void {
    // Les sections ont besoin de la carte (centre de la vue pour les nouvelles formes).
    if (this._map !== this._mapView) this._mapView = this._map;
    // Menu d'appui long ou fenêtre d'obstacle : focus dedans à l'ouverture (clavier, lecteurs
    // d'écran), rendu à l'élément d'origine à la fermeture.
    for (const [prop, selector] of [
      ["_hold", ".hold-menu button:not([disabled])"],
      ["_obstacle", ".popup .banner-close"],
    ] as const) {
      if (!changed.has(prop)) continue;
      const before = changed.get(prop);
      if (this[prop] && !before) {
        this._returnFocus = deepActiveElement();
        this.renderRoot.querySelector<HTMLElement>(selector)?.focus();
      } else if (!this[prop] && before) {
        this._returnFocus?.focus?.();
        this._returnFocus = undefined;
      }
    }
  }

  /**
   * Aperçu reconstruit plus petit (mémoire) : utilisé tant que la section montre le même
   * aperçu ; sa reconstruction redessine la vue (sinon l'aperçu restait blanc).
   */
  private _smallerOverride = new SmallerPreview(() => this.requestUpdate());

  /** Modèle de l'aperçu affiché (reconstruit plus petit s'il a dépassé la mémoire). */
  private _overrideModel(mapState: MapState): MapModel | undefined {
    const preview = mapState.override?.model;
    // Aperçu fermé ou remplacé : l'ancien modèle reconstruit n'est plus gardé.
    this._smallerOverride.forget(preview);
    return this._smallerOverride.model(preview);
  }

  /** Élément qui avait le focus avant l'ouverture d'un menu ou d'une fenêtre. */
  private _returnFocus?: HTMLElement;

  // --- Données --------------------------------------------------------------

  private _updateProgress(): void {
    this._progress = this._tracker.update(this._model, this._vacuum, this._lastMap?.task);
    // États des pièces pour les étiquettes : nouvel objet seulement s'ils changent.
    const rooms = this._progress?.rooms ?? [];
    const key = rooms.map((r) => `${r.id}:${r.state}`).join(",");
    if (key !== this._roomStatesKey) {
      this._roomStatesKey = key;
      this._roomStates = rooms.length ? new Map(rooms.map((r) => [r.id, r.state])) : undefined;
    }
  }

  /** L'affichage propose les onglets (sinon pas de « sélectionner » ni « réglages » dans le menu). */
  protected _hasSections(): boolean {
    return true;
  }

  /**
   * Change d'onglet ; si la section affichée a des modifications non enregistrées,
   * l'utilisateur confirme d'abord. Renvoie faux si le changement est abandonné.
   */
  protected _goSection(section: Section): boolean {
    if (section === this._currentSection) return true;
    if (!this.confirmLeave()) return false;
    this._section = section;
    return true;
  }

  /** La section affichée a des modifications non enregistrées. */
  hasUnsaved(): boolean {
    return !!this._sectionEl?.isDirty();
  }

  /**
   * Quitter la section affichée (onglet, robot, fenêtre fermée) : si elle a des
   * modifications non enregistrées, l'utilisateur confirme d'abord.
   */
  confirmLeave(): boolean {
    return !this.hasUnsaved() || confirm(this.t("unsaved_confirm"));
  }

  /** Ouvre un onglet puis agit sur sa section (une fois affichée). */
  private async _withSection(section: Section, action: (el: SectionBase) => void): Promise<void> {
    if (!this._goSection(section)) return;
    openSection(this, section);
    // Onglet chargé à la demande : attendre qu'il soit là (sinon l'action serait perdue).
    const tag = SECTIONS.find((s) => s.id === section)?.tag;
    if (tag && !(await this._loader.load(tag))) return;
    await this.updateComplete;
    if (this._sectionEl) action(this._sectionEl);
  }

  protected _toggleLock(): void {
    this._locked = !this._locked;
    saveMapFlag(this.device?.entry_id, "lock", this._locked);
  }

  protected _toggleTilt(): void {
    this._tilted = !this._tilted;
    saveMapFlag(this.device?.entry_id, "tilt", this._tilted);
    this._syncNative();
  }

  protected _toggleNative(): void {
    this._native = !this._native;
    saveMapFlag(this.device?.entry_id, "native", this._native);
    this._syncNative();
  }

  /**
   * Flux de l'image native : ouvert tant que la carte en direct l'est, que la carte native
   * est choisie (robot avec caméra de carte) et qu'elle peut s'afficher (pas en 3D, où le
   * serveur la calculerait pour rien). Un échec n'est pas réessayé en boucle : le prochain
   * abonnement à la carte (reconnexion, retour sur la page) le relance. Liaison coupée : rien
   * n'est demandé, une demande mise en attente s'ajouterait à celle de la reconnexion.
   */
  private _syncNative(): void {
    const hass = this.hass;
    const online = !!hass && hass.connection.connected !== false;
    const want = online && this._native && !this._tilted && !!this._mapCamera && this._feed.active && !!this.device;
    const entry = this.device?.entry_id;
    this._nativeFeed.sync(want, (cb) => subscribeNativeMap(hass!, entry!, cb));
    // Carte native quittée : l'image n'est plus gardée (elle pourrait dater au retour).
    if (!this._native) this._nativeFeed.clear();
  }

  /** Caméra de la carte en direct (image du moteur de rendu de l'intégration). */
  private get _mapCamera(): string | undefined {
    return this.device?.entities.camera?.map_map;
  }

  /**
   * Image native à afficher : en vue de dessus, sur la carte en direct, hors édition des
   * zones (formes de l'éditeur et zones de l'image se superposeraient).
   */
  private _nativeImage(model: MapModel | undefined, mapState: MapState): NativeImage | null {
    const allowed = nativeAllowed({
      enabled: this._native,
      tilted: this._tilted,
      preview: !!mapState.override || model !== this._model,
      editingZones: mapState.hideRestrictions,
    });
    const next = allowed ? nativeImageFor(model, this._nativeFeed.frame) : null;
    // Même objet tant que l'image ne change pas : la carte n'est pas re-rendue à chaque
    // mise à jour de HA.
    if (!sameNative(next, this._nativeRef)) this._nativeRef = next;
    return this._nativeRef;
  }

  protected get _vacuum(): HassEntity | undefined {
    return vacuumOf(this.hass, this.device);
  }

  /** Ordre de nettoyage activé sur le robot : numéros sur les étiquettes. */
  private get _showOrder(): boolean {
    const id = this.device?.entities.switch?.cleaning_sequence;
    return !!id && this.hass?.states[id]?.state === "on";
  }

  protected get _sections() {
    // Édition de la carte et Planning : réservés aux administrateurs, comme la configuration des
    // automatisations dans HA (les autres voient le prochain départ dans l'Agenda).
    const all = SECTIONS.filter((s) => !s.admin || isAdmin(this.hass));
    if (!this.tabs?.length) return all;
    const allowed = all.filter((s) => this.tabs!.includes(s.id));
    if (allowed.length) return allowed;
    // Carte limitée à des onglets réservés, vue par un non-administrateur : ceux-là seuls (ils
    // disent qu'ils sont réservés), pas tous les autres. Onglets inconnus seulement : tous.
    const configured = SECTIONS.filter((s) => this.tabs!.includes(s.id));
    return configured.length ? configured : all;
  }

  protected get _mapState(): MapState {
    return this._sectionEl?.stableMapState() ?? DEFAULT_MAP_STATE;
  }

  // --- Rendu ----------------------------------------------------------------

  /** Blocs de l'onglet présentés en cartes (vue « console »). */
  protected readonly _console: boolean = false;

  /** Onglet réellement affiché (le premier autorisé si l'onglet mémorisé est exclu). */
  protected get _currentSection(): Section {
    const sections = this._sections;
    return sections.some((s) => s.id === this._section) ? this._section : sections[0].id;
  }

  /** Onglets chargés à la demande. */
  private readonly _loader = new SectionLoader(() => this.requestUpdate());

  protected _renderSection() {
    const current = this._currentSection;
    const { tag } = this._sections.find((s) => s.id === current)!;
    if (!this._loader.ready(tag)) {
      // Échec : connexion perdue, ou mise à jour de l'intégration (anciens fichiers retirés).
      return this._loader.failed(tag)
        ? html`<div class="section-failed" role="alert">
            <span>${this.t("tab_load_failed")}</span>
            <button class="banner-close" @click=${() => location.reload()}>${this.t("reload")}</button>
          </div>`
        : renderLinesSkeleton(this.t("loading"));
    }
    // Un autre robot : nouvelle section, pour ne rien garder (sélections, brouillons) de l'ancien.
    const key = `${tag}:${this.device?.entry_id}`;
    if (this._sectionCache?.key !== key) {
      const fresh = document.createElement(tag) as SectionBase;
      fresh.classList.add("section");
      this._sectionCache = { key, el: fresh };
    }
    const el = this._sectionCache.el;
    el.toggleAttribute("console", this._console);
    el.hass = this.hass;
    el.device = this.device;
    el.model = this._model;
    el.mapView = this._mapView;
    el.localFloor = localFloorOf(this._localFeed.floors, this._model?.floorId);
    el.localFloors = this._localFeed.floors;
    return el;
  }

  private _renderStatus(vac: HassEntity) {
    const a = vac.attributes;
    const battery = batteryOf(vac);
    return html`
      <div class="status">
        <span class="chip state">${stateText(this.hass, vac)}</span>
        ${battery !== undefined ? html`<span class="chip">${icon(mdiBattery, 16)} ${battery} %</span>` : nothing}
        ${a.cleaned_area ? html`<span class="chip">${icon(mdiFloorPlan, 16)} ${a.cleaned_area} m²</span>` : nothing}
        ${a.cleaning_time ? html`<span class="chip">${icon(mdiTimerOutline, 16)} ${a.cleaning_time} min</span>` : nothing}
        ${this._progress?.ratio !== undefined ? html`<span class="chip">${icon(mdiBroom, 16)} ${Math.round(this._progress.ratio * 100)} %</span>` : nothing}
      </div>
    `;
  }

  /**
   * Couche « carte » : la carte et tout ce qui flotte dessus (état, erreurs,
   * nouvelle carte, photo d'obstacle, boutons localiser / verrouiller).
   * @param withStatus puces d'état sur la carte (inutile si un en-tête les affiche).
   * @param withFabs boutons localiser / verrouiller flottants (sinon : _renderMapButtons ailleurs).
   */
  protected _renderMapLayer(withStatus: boolean, withFabs = true) {
    const vac = this._vacuum;
    const mapState = this._mapState;
    const model = this._overrideModel(mapState) ?? this._model;
    const local = localFloorOf(this._localFeed.floors, model?.floorId);
    // Aperçu (historique, récupération) : ses numéros de pièce ne sont pas ceux du nettoyage en cours.
    const roomStates = mapState.override ? undefined : this._roomStates;
    return html`
      ${model && !model.empty
        ? html`<dc-map-view
            .model=${model}
            .preview=${!!mapState.override}
            .palette=${this._palette}
            .selected=${mapState.selected}
            .shapes=${mapState.shapes}
            .hideRestrictions=${mapState.hideRestrictions}
            .showOrder=${this._showOrder}
            .orderOverride=${mapState.order}
            .cooperative=${this.cooperative}
            .locked=${this._locked}
            .tilted=${this._tilted}
            .native=${this._nativeImage(model, mapState)}
            .background=${mapState.background ?? local.background ?? null}
            .cleaningZones=${zonesOf(local)}
            .hintTouch=${this.t("hint_two_fingers")}
            .hintWheel=${this.t("hint_ctrl_wheel")}
            .deleteLabel=${this.t("delete")}
            .obstacleLabel=${this.t("obstacle_label")}
            .renderFailedLabel=${this.t("map_error")}
            .obstacleName=${this._obstacleNameOf}
            @map-tap=${(e: CustomEvent<MapTapDetail>) => this._sectionEl?.onMapTap(e.detail)}
            @shape-change=${(e: CustomEvent<Shape>) => this._sectionEl?.onShapeChange(e.detail)}
            @shape-delete=${(e: CustomEvent<Shape>) => this._sectionEl?.onShapeDelete(e.detail)}
            @shape-tap=${(e: CustomEvent<ShapeTapDetail>) => this._sectionEl?.onShapeTap(e.detail.shape, e.detail.mm)}
            @map-too-large=${() => {
              // Canvas refusé (mémoire) : la carte affichée est reconstruite à plus petite échelle,
              // carte en direct comme aperçu (historique, récupération, Wi-Fi).
              const preview = mapState.override?.model;
              if (preview) this._smallerOverride.shrink(preview);
              else if (this._lastMap) this._model = this._buildModel(this._lastMap);
            }}
            @obstacle-tap=${(e: CustomEvent<Obstacle>) => {
              this._obstacle = e.detail;
              this._obstaclePopup.opened(!!mapState.override);
            }}
            @map-hold=${(e: CustomEvent<MapHoldDetail>) => {
              // Carte d'aperçu (récupération, historique) : ses pièces et ses points ne sont pas
              // ceux du robot, aucune action. Carte Wi-Fi : seulement placer le routeur.
              const preview = mapState.override?.model;
              if (preview && !preview.wifi) return;
              haptic("medium");
              this._hold = e.detail;
            }}
            .roomStates=${roomStates}
          ></dc-map-view>`
        : this._error || this._noMap || model
          ? html`<div class="message">${this._error ? this.t("map_error") : this.t("empty_map")}</div>`
          : renderMapSkeleton(this.t("loading_map"))}
      ${this._stale && !mapState.override ? html`<div class="chip stale" role="status">${this.t("map_stale")}</div>` : nothing}
      ${mapState.override
        ? html`<div class="banner">
            <span>${mapState.override.label}</span>
            <button class="banner-close" @click=${() => this._sectionEl?.onOverrideClose()}>${icon(mdiClose, 18)} ${this.t("back_to_live")}</button>
          </div>`
        : vac
          ? html`<div class="top ${withFabs ? "" : "full"}">
              ${withStatus ? this._renderStatus(vac) : nothing}
              <dc-error-banner .hass=${this.hass} .device=${this.device}></dc-error-banner>
              <dc-temp-map-banner .hass=${this.hass} .device=${this.device}></dc-temp-map-banner>
            </div>`
          : nothing}
      ${this._obstacle ? this._obstaclePopup.render(this._obstacle) : nothing}
      ${this._hold ? this._holdMenu.render(this._hold) : nothing}
      ${withFabs
        ? renderMapTools(
            {
              open: this._tools.open,
              active: this._locked || this._tilted || (this._native && !!this._mapCamera),
              label: this.t("map_tools"),
              onToggle: () => {
                haptic("light");
                this._tools.set(!this._tools.open);
              },
              onClose: () => {
                this._tools.set(false);
                // Fermé au clavier : le focus revient au bouton menu.
                this.renderRoot.querySelector<HTMLButtonElement>(".tools .menu")?.focus();
              },
            },
            this._mapButtonList("fab"),
          )
        : nothing}
    `;
  }

  /** Boutons localiser / verrouiller / 3D / carte native (dans le menu flottant ou dans un en-tête). */
  protected _renderMapButtons(cls: string) {
    return this._mapButtonList(cls);
  }

  private _mapButtonList(cls: string) {
    const list = [
      html`<button class=${cls} title=${this.t("locate_robot")} @click=${() => this._map?.locate()}>${icon(mdiCrosshairsGps)}</button>`,
      html`<button class="${cls} lock ${this._locked ? "on" : ""}" title=${this.t("lock_map")} aria-pressed=${this._locked ? "true" : "false"} @click=${this._toggleLock}>
        ${icon(this._locked ? mdiLock : mdiLockOpenVariant)}
      </button>`,
      html`<button class="${cls} tilt ${this._tilted ? "on" : ""}" title=${this.t("view_3d")} aria-pressed=${this._tilted ? "true" : "false"} @click=${this._toggleTilt}>
        <span class="tilt-text">${this._tilted ? "2D" : "3D"}</span>
      </button>`,
    ];
    if (this._mapCamera)
      list.push(
        html`<button class="${cls} native ${this._native ? "on" : ""}" title=${this.t("map_native")} aria-pressed=${this._native ? "true" : "false"} @click=${this._toggleNative}>
          ${icon(mdiImageOutline)}
        </button>`,
      );
    return list;
  }
}
