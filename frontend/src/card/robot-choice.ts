// Robot choisi avec le sélecteur d'une carte (carte complète ou tuile) :
// mémorisé dans le navigateur, sinon le robot de la configuration.

import { pickDevice, type DeviceInfo } from "../api";
import { readStored, writeStored } from "../browser-storage";

export class RobotChoice {
  private _chosen?: string;
  private _default?: string;
  /** Dernier robot affiché. */
  private _shown?: string;

  /**
   * @param kind type de carte (clé de mémorisation séparée par type)
   * @param onChange appelé après un choix (pour redessiner la carte)
   */
  constructor(
    private readonly _kind: "card" | "tile",
    private readonly _onChange: () => void,
  ) {}

  private get _key(): string {
    return `dreame_control.${this._kind}.robot.${this._default ?? "default"}`;
  }

  /**
   * À appeler depuis setConfig : robot par défaut de la carte. Sélecteur désactivé : le
   * choix mémorisé est ignoré (sinon la carte resterait sur un autre robot que celui
   * configuré, sans moyen d'y revenir), mais pas supprimé : la clé est partagée par
   * les cartes du même type et du même robot par défaut, dont d'autres peuvent garder
   * leur sélecteur.
   */
  load(defaultEntry?: string, selectorEnabled = true): void {
    this._default = defaultEntry;
    this._chosen = selectorEnabled ? (readStored(this._key) ?? undefined) : undefined;
    this._shown = undefined;
  }

  choose(entryId: string): void {
    this._chosen = this._shown = entryId;
    writeStored(this._key, entryId);
    this._onChange();
  }

  /**
   * Robot affiché : le choix s'il existe encore, sinon celui de la configuration.
   * @param unsaved modifications en cours sur le robot affiché en attendant que l'autre démarre :
   *   on n'en change pas, elles seraient perdues.
   */
  pick(devices: DeviceInfo[], unsaved = false): DeviceInfo | undefined {
    const find = (id?: string) => devices.find((d) => d.entry_id === id);
    const device = (unsaved ? find(this._shown) : undefined) ?? find(this._chosen) ?? pickDevice(devices, this._default);
    this._shown = device?.entry_id;
    return device;
  }
}
