// Pièces d'un étage dans l'ordre de nettoyage du robot : pour répéter un « nettoyage complet »
// (le robot ne répète pas son nettoyage complet, mais répète un nettoyage par pièces).

import type { MapModel } from "./model";

/** Pièces de l'étage affiché, dans leur ordre de nettoyage (masquées exclues). */
export const allRoomsOf = (model: MapModel | undefined): number[] =>
  [...(model?.rooms ?? [])].filter((r) => !r.hidden).sort((a, b) => a.order - b.order || a.id - b.id).map((r) => r.id);
