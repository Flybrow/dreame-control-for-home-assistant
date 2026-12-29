// Entités de Home Assistant proposées dans une liste de l'éditeur de programmation.

import type { HassEntity, HomeAssistant } from "../ha-types";

export interface EntityOption {
  id: string;
  name: string;
}

/** Nom affiché d'une entité ; son identifiant si elle n'existe pas (ou plus). */
export const entityName = (hass: HomeAssistant | undefined, id: string): string => String(hass?.states[id]?.attributes.friendly_name ?? id);

const byName = (a: EntityOption, b: EntityOption) => a.name.localeCompare(b.name);

/**
 * Liste des entités retenues par `accept`, dans l'ordre `order`. Gardée d'un rendu à l'autre (même
 * tableau) tant qu'aucune n'apparaît, ne disparaît ni ne change de nom : l'éditeur est redessiné à
 * chaque changement d'état, et une grande installation compte des milliers d'entités à trier.
 */
export const entityOptions = (accept: (e: HassEntity) => boolean, order = byName) => {
  let found: EntityOption[] = [];
  let sorted: EntityOption[] = [];
  return (hass: HomeAssistant): readonly EntityOption[] => {
    const next = Object.values(hass.states)
      .filter(accept)
      .map((e) => ({ id: e.entity_id, name: entityName(hass, e.entity_id) }));
    if (next.length !== found.length || next.some((e, i) => e.id !== found[i].id || e.name !== found[i].name)) {
      found = next;
      sorted = [...next].sort(order);
    }
    return sorted;
  };
};
