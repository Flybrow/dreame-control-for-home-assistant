// <dc-migration-card> : remplacer Dreame Vacuum par Dreame Control sans rien casser.
// Aperçu des entités renommées, puis bascule après confirmation ; ensuite, correction
// (rejouable) des automatisations qui utilisent encore Dreame Vacuum.

import { html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import { customElement } from "../custom-element";
import { DOMAIN, entityRegistry, errorText, isAdmin, isRunning, migrationPlan, notifyDevicesChanged, type DeviceInfo, type MigrationPlan, type Rename } from "../api";
import { listAllAutomations, listRobotAutomations, notifySchedulesChanged, openInHa, readAutomationFile, type RobotAutomation } from "./automations";
import {
  affectedAutomations,
  clearPendingFix,
  doneRenames,
  isDismissedRepair,
  loadPendingFix,
  mergeFixes,
  migrationContext,
  migrationState,
  renamesDone,
  repairKeys,
  retargetAutomation,
  saveDismissedRepair,
  savePendingFix,
  sourceRefsOf,
  type AutomationRef,
  type MigrationContext,
  type RegistryEntity,
} from "./migration-rules";
import { sectionStyles } from "./styles";
import { type Message, renderMessage } from "./widgets";
import { DcElement } from "./dc-element";

type Affected = ReturnType<typeof affectedAutomations>;

/** Clés de toutes les automatisations listées par la carte de reprise. */
const keysOf = ({ editable, todo, manual }: Affected): string[] => repairKeys([...editable, ...todo.map((e) => e.automation), ...manual]);

@customElement("dc-migration-card")
export class DcMigrationCard extends DcElement {
  @property({ attribute: false }) device?: DeviceInfo;

  @state() private _plan?: MigrationPlan;
  /** Plan illisible alors que Dreame Vacuum est (ou était) là : dit à l'utilisateur. */
  @state() private _planError?: Message;
  @state() private _details = false;
  @state() private _busy = false;
  @state() private _message?: Message;
  /** Automatisations du robot (pour reporter les nouveaux identifiants après la bascule). */
  @state() private _automations?: RobotAutomation[];
  /** Automatisations illisibles (raison, ou leurs noms) : la bascule ne pourra pas les corriger. */
  @state() private _automationsError?: string;
  /** Appareil et entités Dreame Vacuum (registre) ; « unknown » si le registre est illisible. */
  @state() private _source?: { deviceIds: string[]; registryIds: string[]; otherRobots?: boolean } | "unknown";
  /** Après la bascule : automatisations encore à corriger (correction rejouable) ; `complete` : toutes ont pu être lues. */
  @state() private _repair?: { affected: Affected; context: MigrationContext; complete: boolean };

  /** Home Assistant et le robot étaient prêts au dernier affichage. */
  private _ready = false;
  /** Numéro de la dernière lecture : les réponses d'une plus ancienne ne comptent plus. */
  private _reading = 0;

  connectedCallback(): void {
    super.connectedCallback();
    this._ready = false;
    this.requestUpdate();
  }

  /** Administrateur (le serveur refuse les autres), Home Assistant joint et démarré, robot chargé. */
  private _canRead(): boolean {
    return !!this.device && !this.device.starting && isAdmin(this.hass) && isRunning(this.hass);
  }

  protected willUpdate(): void {
    // Pas encore prêt : attendre, ne rien décider ; tout est relu à chaque retour (la lecture d'avant
    // a pu échouer), sauf pendant une correction en cours.
    const ready = this._canRead();
    if (ready && !this._ready && !this._busy) this._load();
    // La liaison revient avant que Home Assistant ne se dise en démarrage : une lecture partie trop
    // tôt a pu échouer, son erreur ne vaut rien.
    if (!ready) this._planError = undefined;
    this._ready = ready;
  }

  private async _load(): Promise<void> {
    const hass = this.hass!;
    const device = this.device!;
    const reading = ++this._reading;
    /** Réponse à écarter : une autre lecture est partie depuis, ou tout sera relu au retour. */
    const stale = () => reading !== this._reading || !this._canRead();
    // Les erreurs de la lecture précédente ne valent plus, ni celle d'une bascule qui n'a pas eu lieu.
    this._automationsError = this._planError = undefined;
    if (this._plan?.available) this._message = undefined;
    const automations = listRobotAutomations(hass, device);
    automations.then(
      (list) => {
        if (stale()) return;
        this._automations = list;
        const unread = list.filter((a) => a.unread);
        if (unread.length) this._automationsError = unread.map((a) => a.name).join(", ");
      },
      (err) => {
        // Pas de liste vide à la place : la bascule ne doit pas croire qu'il n'y a rien à corriger.
        if (!stale()) this._automationsError = errorText(err, this.hass);
      },
    );
    let plan: MigrationPlan | undefined;
    let planError: Message | undefined;
    try {
      plan = await migrationPlan(hass, device.entry_id);
    } catch (err) {
      // Sans Dreame Vacuum, maintenant ou avant la bascule, il n'y avait rien à proposer.
      const concerned = !!loadPendingFix(device.entry_id) || Object.values(hass.entities ?? {}).some((e) => e.platform === "dreame_vacuum");
      if (concerned) planError = this._failure(err);
    }
    if (stale()) return;
    this._plan = plan;
    this._planError = planError;
    if (!plan?.available) return this._loadRepair(automations);
    // Appareil et entités de Dreame Vacuum (supprimés par la bascule) : références à signaler.
    const source = await entityRegistry<RegistryEntity>(hass).then(
      (entries) => sourceRefsOf(entries, device.device_ids ?? []),
      () => "unknown" as const,
    );
    if (!stale()) this._source = source;
  }

  /** Entités du robot sous Dreame Control. */
  private _robotEntities(): string[] {
    return Object.values(this.device?.entities ?? {}).flatMap((byKey) => Object.values(byKey));
  }

  private _context(renames: readonly Rename[], source: { deviceIds: string[]; registryIds: string[] } | "unknown" | undefined): MigrationContext {
    return migrationContext({ renames, robotEntities: this._robotEntities(), services: this.hass?.services?.[DOMAIN], source });
  }

  /**
   * Pas (ou plus) de Dreame Vacuum : reste-t-il des automatisations à corriger ? Correction
   * enregistrée avant la bascule, ou actions dreame_vacuum.* qui visent ce robot. `announced` :
   * une correction vient d'en annoncer à changer à la main, elles restent nommées.
   */
  private async _loadRepair(robotAutomations?: Promise<RobotAutomation[]>, announced = false): Promise<void> {
    const hass = this.hass;
    const device = this.device;
    if (!hass || !device) return;
    const reading = this._reading;
    const pending = loadPendingFix(device.entry_id);
    let repair: typeof this._repair;
    try {
      // Correction enregistrée : les automatisations qui visent un identifiant disparu ne sont
      // plus liées au robot, il faut toutes les relire.
      const found: AutomationRef[] = pending ? await listAllAutomations(hass) : await (robotAutomations ?? listRobotAutomations(hass, device));
      // Reprise : toutes les automatisations de HA sont relues ; un registre illisible avant
      // la bascule n'est pas transposé (tout déclencheur d'appareil serait signalé).
      const context = this._context(pending ? renamesDone(pending.renames, await entityRegistry<RegistryEntity>(hass)) : [], pending ?? undefined);
      // Nos programmations, relues dans le fichier de HA : si elles viennent d'être réécrites, la
      // configuration chargée est encore l'ancienne (HA les recharge en tâche de fond). Absente du
      // fichier (paquet YAML), on ne peut pas la réécrire : listée comme celles de l'utilisateur.
      const fresh = new Map<AutomationRef, AutomationRef>();
      const reread = async (a: AutomationRef & { id: string }) => {
        const config = await readAutomationFile(hass, a.id).catch(() => a.config);
        fresh.set(a, config ? { ...a, config } : { ...a, id: undefined });
      };
      await Promise.all(affectedAutomations(found, context).editable.map(reread));
      const affected = affectedAutomations(found.map((a) => fresh.get(a) ?? a), context);
      // Ignorées une à une (ex. automatisation YAML) : elles ne refont pas apparaître la carte.
      const nothingNew = isDismissedRepair(device.entry_id, keysOf(affected));
      // Oubliée seulement si tout a pu être lu : plus rien ne retrouverait, ensuite, une
      // automatisation qui vise un identifiant disparu.
      const complete = isRunning(this.hass) && !found.some((a) => a.unread);
      if (pending && complete && nothingNew) clearPendingFix(device.entry_id);
      const listed = affected.editable.length || affected.todo.length || ((pending || announced) && affected.manual.length);
      if (listed && !nothingNew) repair = { affected, context, complete };
    } catch {
      // Illisible sur le moment : la correction enregistrée est gardée, tout est relu au prochain affichage.
    }
    if (reading === this._reading) this._repair = repair;
  }

  /** Met à jour les programmations de Dreame Control (jamais les automatisations de l'utilisateur,
   *  listées avec les changements à faire) ; @returns compte rendu, aucun s'il n'y avait rien à faire. */
  private async _fixAutomations({ editable, todo, manual }: Affected, context: MigrationContext): Promise<Message | undefined> {
    const hass = this.hass!;
    let updated = 0;
    let failed = 0;
    const manualNames = new Set([...manual, ...todo.map((e) => e.automation)].map((a) => a.name));
    const api = {
      // Relecture juste avant d'écrire : rien de ce qui a été modifié entre-temps n'est perdu.
      get: (id: string) => hass.callApi<Record<string, any>>("GET", `config/automation/config/${encodeURIComponent(id)}`),
      save: (id: string, config: Record<string, any>) => hass.callApi("POST", `config/automation/config/${encodeURIComponent(id)}`, config),
    };
    for (const automation of editable) {
      const outcome = await retargetAutomation(automation.id, context, api);
      if (outcome === "updated") updated += 1;
      else if (outcome === "manual") manualNames.add(automation.name);
      else if (outcome === "failed") failed += 1;
    }
    if (updated) notifySchedulesChanged();
    const left = failed + manualNames.size;
    return updated || left ? { text: this.t("migration_automations_done", { count: updated, failed, manual: manualNames.size }), error: !!left } : undefined;
  }

  private async _run(): Promise<void> {
    if (!this.hass || !this.device || !this._plan) return;
    const state = this._state();
    if (state === "loading" || state === "busy" || state === "nothing") return;
    if (state === "without_automations" && !confirm(this.t("migration_confirm_without_automations"))) return;
    if (!confirm(this.t("migration_confirm"))) return;
    const entryId = this.device.entry_id;
    const planRenames = this._plan.renames ?? [];
    const source = this._source;
    // Enregistrée AVANT la bascule : si l'onglet se ferme pendant, la correction reste possible.
    const fix = {
      renames: planRenames,
      deviceIds: source && source !== "unknown" ? source.deviceIds : [],
      registryIds: source && source !== "unknown" ? source.registryIds : [],
      // Registre illisible : on ne sait pas s'il reste un autre robot (prudence).
      otherRobots: source === "unknown" || source === undefined ? true : !!source.otherRobots,
    };
    // Reprise : celle d'avant l'interruption connaît seule les renommages déjà faits et l'appareil supprimé.
    const interrupted = this._plan.resume ? loadPendingFix(entryId) : undefined;
    savePendingFix(entryId, interrupted ? mergeFixes(interrupted, fix) : fix);
    this._startWriting();
    try {
      const res = await this.hass.callWS<{ renamed: number; failed: unknown[] }>({
        type: `${DOMAIN}/migration/run`,
        entry_id: entryId,
      });
      let text = this.t("migration_done", { count: res.renamed, failed: res.failed.length });
      // Automatisations qui visaient les anciens identifiants Dreame Control, les actions
      // dreame_vacuum.* ou l'appareil Dreame Vacuum : HA ne les réécrit pas. Fait ici, dans la
      // bascule demandée par l'utilisateur, renommages réussis seuls.
      const renames = doneRenames(planRenames, res.failed as Array<{ entity?: string }>);
      const context = this._context(renames, source);
      const report = await this._fixAutomations(affectedAutomations(this._automations ?? [], context), context);
      if (report) text += " " + report.text;
      if (this._automationsError) text += " " + this.t("migration_automations_unreadable", { error: this._automationsError });
      this._message = { text, error: !!report?.error || !!this._automationsError };
      this._plan = { available: false };
      // Entités renommées : la page recharge la liste des robots.
      notifyDevicesChanged();
      // Tout est corrigé : la correction enregistrée est oubliée. Sinon ce qui reste est listé et
      // proposé : à changer soi-même, illisible ou refusé par HA, d'avant une interruption.
      await this._loadRepair();
    } catch (err) {
      this._message = this._failure(err);
    } finally {
      this._busy = false;
    }
  }

  /** Écriture en cours : boutons bloqués, et les lectures parties avant ne comptent plus. */
  private _startWriting(): void {
    this._busy = true;
    this._message = undefined;
    this._reading++;
  }

  /** Reprise : corrige ce qui reste, puis relit ce qui est encore à faire. */
  private async _runRepair(): Promise<void> {
    const repair = this._repair;
    if (!repair || !this.hass || !this.device || this._busy) return;
    this._startWriting();
    try {
      this._message = (await this._fixAutomations(repair.affected, repair.context)) ?? { text: this.t("migration_repair_nothing") };
      await this._loadRepair(undefined, true);
    } catch (err) {
      this._message = this._failure(err);
    } finally {
      this._busy = false;
    }
  }

  private _dismissRepair(): void {
    if (this.device && this._repair) {
      // Ignorées une à une (la carte ne revient que pour une autre) ; la correction en
      // attente est abandonnée (sinon toutes les automatisations seraient relues à chaque
      // affichage, pour une liste qui ne se vide jamais), sauf s'il en reste à lire.
      saveDismissedRepair(this.device.entry_id, keysOf(this._repair.affected));
      if (this._repair.complete) clearPendingFix(this.device.entry_id);
    }
    this._repair = undefined;
  }

  private _state() {
    return migrationState({
      busy: this._busy,
      renames: this._plan?.renames?.length ?? 0,
      // Registre lu aussi (appareil Dreame Vacuum à signaler) avant de proposer la bascule.
      automationsLoaded: this._automations !== undefined && this._source !== undefined,
      automationsError: !!this._automationsError,
    });
  }

  protected updated(): void {
    // Rien à proposer (pas de Dreame Vacuum) : la carte disparaît.
    this.toggleAttribute("hidden", !(this._plan?.available || this._planError || this._message || this._repair));
  }

  render() {
    const plan = this._plan;
    const repair = this._repair ? this._renderRepair(this._repair.affected) : nothing;
    // Compte rendu, suivi des automatisations encore à modifier (changements à faire).
    if (this._message) return html`${renderMessage(this._message)}${repair}`;
    if (this._planError) return html`<h3 class="block-title">${this.t("migration_title")}</h3>${renderMessage(this._planError)}${repair}`;
    if (!plan?.available) return repair;
    const renames = plan.renames ?? [];
    // Entités de Dreame Vacuum sans équivalent : elles disparaîtront avec lui.
    const unmatched = plan.unmatched ?? [];
    return html`
      <h3 class="block-title">${this.t("migration_title")}</h3>
      <div class="item" style="flex-direction:column;align-items:stretch">
        <div class="hint">
          ${plan.resume
            ? this.t("migration_resume", { count: renames.length })
            : this.t("migration_text", { source: plan.source_title ?? "Dreame Vacuum", count: renames.length })}
        </div>
        ${unmatched.length
          ? html`<div role="status" aria-live="polite" class="message error" style="margin-top:8px">${this.t("migration_unmatched", { count: unmatched.length })}</div>
              <div class="sub" style="max-height:120px;overflow:auto;font-family:monospace;font-size:12px">
                ${unmatched.map((key) => html`<div>${key}</div>`)}
              </div>`
          : nothing}
        ${this._automationsError
          ? html`<div role="status" aria-live="polite" class="message error" style="margin-top:8px">
              ${this.t("migration_automations_unreadable", { error: this._automationsError })}
            </div>`
          : this._automations === undefined && renames.length
            ? html`<div class="hint" style="margin-top:8px">${this.t("loading")}</div>`
            : nothing}
        ${this._renderAutomations(renames)}
        <button class="btn" style="align-self:flex-start;margin-top:8px" @click=${() => (this._details = !this._details)}>
          ${this.t(this._details ? "migration_hide" : "migration_show")}
        </button>
        ${this._details
          ? html`<div class="sub" style="max-height:200px;overflow:auto;margin-top:8px;font-family:monospace;font-size:12px">
              ${renames.map((r) => html`<div>${r.from} → <b>${r.to}</b></div>`)}
            </div>`
          : nothing}
        <button class="btn primary" style="margin-top:8px" ?disabled=${["nothing", "busy", "loading"].includes(this._state())} @click=${this._run}>
          ${this.t("migration_run")}
        </button>
      </div>
    `;
  }

  /** Reprise de la correction des automatisations (bascule déjà faite). */
  private _renderRepair(affected: Affected) {
    return html`
      <h3 class="block-title">${this.t("migration_repair_title")}</h3>
      <div class="item" style="flex-direction:column;align-items:stretch">
        <div class="hint">${this.t("migration_repair_text")}</div>
        ${this._renderAffected(affected, "migration_repair_schedules")}
        <div class="actions" style="margin-top:8px">
          ${affected.editable.length
            ? html`<button class="btn primary" ?disabled=${this._busy} @click=${this._runRepair}>${this.t("migration_repair_run")}</button>`
            : nothing}
          <button class="btn" ?disabled=${this._busy} @click=${this._dismissRepair}>${this.t("migration_repair_dismiss")}</button>
        </div>
      </div>
    `;
  }

  /** Automatisations touchées : mises à jour par la bascule, ou à corriger à la main. */
  private _renderAutomations(renames: readonly Rename[]) {
    if (!this._automations || this._source === undefined) return nothing;
    return this._renderAffected(affectedAutomations(this._automations, this._context(renames, this._source)), "migration_automations");
  }

  /** @param schedules annonce des programmations : mises à jour par la bascule, ou par la correction. */
  private _renderAffected({ editable, todo, manual }: Affected, schedules: "migration_automations" | "migration_repair_schedules") {
    if (!editable.length && !todo.length && !manual.length) return nothing;
    return html`
      ${editable.length
        ? html`<div class="hint" style="margin-top:8px">${this.t(schedules, { count: editable.length })}</div>
            <div class="sub" style="max-height:120px;overflow:auto;font-size:12px">
              ${editable.map((automation) => html`<div>${automation.name}</div>`)}
            </div>`
        : nothing}
      ${todo.length
        ? html`<div role="status" aria-live="polite" class="message error" style="margin-top:8px">${this.t("migration_automations_todo", { count: todo.length })}</div>
            <div class="sub todo" style="font-size:12px">
              ${todo.map(
                ({ automation, changes }) => html`<div style="margin-top:6px">
                  <b>${automation.name}</b>
                  ${automation.id
                    ? html`<button class="btn" style="margin-left:6px" @click=${() => openInHa(automation.id)}>${this.t("open_in_ha")}</button>`
                    : nothing}
                  <div style="font-family:monospace;overflow-wrap:anywhere">${changes.map((c) => html`<div>${c}</div>`)}</div>
                </div>`,
              )}
            </div>`
        : nothing}
      ${manual.length
        ? html`<div role="status" aria-live="polite" class="message error" style="margin-top:8px">${this.t("migration_automations_manual", { count: manual.length })}</div>
            <div class="sub" style="font-size:12px">${manual.map((a) => html`<div>${a.name}</div>`)}</div>`
        : nothing}
    `;
  }

  static styles = sectionStyles;
}
