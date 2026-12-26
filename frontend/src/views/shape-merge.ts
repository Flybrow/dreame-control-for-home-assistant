// Éditeur de carte : modifications en cours reportées sur la carte actuelle. Elle a pu changer
// entre-temps (appli Dreame, autre écran), ou ne pas montrer encore ce qui vient d'être
// enregistré. Sans interface : testé à part.

import { normalized, type Shape } from "../map/shapes";

/** Le robot peut recaler une forme sur ses cases (mm). */
const CELL = 50;

/** Zone de nettoyage : gardée par HA, suivie par son identifiant. Les autres en changent à chaque carte reçue. */
const isNamed = (s: Shape): boolean => s.style === "cleaning-zone";

/**
 * Nom et réglages. Le type d'un tapis est laissé de côté : il se règle à part, et c'est toujours
 * celui du robot qui est envoyé (carpet-rules.ts).
 */
const detailsOf = (s: Shape): string => JSON.stringify([s.label ?? "", { ...s.meta, carpetType: undefined }]);

/** La même forme, exactement. */
const identical = (a: Shape, b: Shape): boolean =>
  a.style === b.style && String(normalized(a)) === String(normalized(b)) && detailsOf(a) === detailsOf(b) && (!isNamed(a) || a.id === b.id);

/** La même forme, peut-être réglée autrement (le robot numérote un tapis ajouté ici). */
const matches = (a: Shape, b: Shape): boolean => {
  if (a.style !== b.style) return false;
  if (isNamed(a)) return a.id === b.id;
  const place = normalized(b);
  return normalized(a).every((v, i) => Math.abs(v - place[i]) <= CELL);
};

/**
 * Carte actuelle, complétée par les sortes de formes qu'elle n'a plus du tout : le robot publie
 * parfois une carte provisoire sans ses zones (début d'un nettoyage). La prendre pour une
 * suppression les effacerait pour de bon. Les zones de nettoyage viennent de HA : toujours sûres.
 */
export const withKnownShapes = (base: readonly Shape[], now: readonly Shape[]): Shape[] => {
  const seen = new Set<string>(["cleaning-zone", ...now.map((s) => s.style)]);
  return [...now, ...base.filter((s) => !seen.has(s.style))];
};

/**
 * Mes modifications (de `base`, l'état d'avant la première, à `mine`) appliquées à la carte
 * actuelle (`theirs`) : ce qui a été ajouté, déplacé ou supprimé ailleurs est gardé.
 * `undefined` : une même forme a changé des deux côtés, impossible de choisir à la place de
 * l'utilisateur.
 */
export const mergeShapes = (base: readonly Shape[], mine: readonly Shape[], theirs: readonly Shape[]): Shape[] | undefined => {
  // Chaque forme de départ retrouvée sur la carte actuelle : identique, sinon à la même place.
  const origin = new Map<Shape, Shape>();
  let gone = [...base];
  for (const same of [identical, matches]) {
    gone = gone.filter((b) => {
      const there = theirs.find((t) => !origin.has(t) && same(b, t));
      if (there) origin.set(there, b);
      return !there;
    });
  }
  // Ma version d'une forme de départ : même identifiant, sinon même place ; absente, je l'ai supprimée.
  const own = new Map(mine.map((s) => [s.id, s]));
  const known = new Set(base.map((s) => s.id));
  const added = new Set(mine.filter((s) => !known.has(s.id)));
  const mineOf = (b: Shape): Shape | undefined => {
    const m = own.get(b.id) ?? [...added].find((s) => matches(b, s));
    if (m) added.delete(m);
    return m;
  };

  const merged: Shape[] = [];
  for (const there of theirs) {
    const b = origin.get(there);
    const m = b && mineOf(b);
    if (!b) merged.push(there); // ajoutée ou déplacée ailleurs
    else if (identical(b, there)) merged.push(...(m ? [m] : [])); // pas touchée ailleurs : ma version
    else if (!m && !isNamed(b)) continue; // supprimée ici, seulement réglée ailleurs
    else if (m && (identical(b, m) || identical(m, there))) merged.push(there); // pas touchée ici, ou pareil
    else if (m && !isNamed(b) && detailsOf(b) === detailsOf(m)) merged.push({ ...there, id: m.id, points: m.points }); // déplacée ici, réglée ailleurs
    else return undefined;
  }
  // Plus sur la carte : supprimées ailleurs, ou déplacées ailleurs. Conflit si j'y ai touché aussi.
  const unknown = theirs.filter((t) => !origin.has(t) && !mine.some((s) => matches(s, t)));
  for (const b of gone) {
    const m = mineOf(b);
    if (m ? !identical(b, m) && !theirs.some((t) => matches(m, t)) : !isNamed(b) && unknown.some((t) => t.style === b.style)) return undefined;
  }
  // Ajout déjà sur la carte (nouvel essai après une erreur) : pas en double.
  const mineOnly = [...added].filter((s) => isNamed(s) || !merged.some((t) => matches(s, t)));
  return [...merged.filter((t) => !mineOnly.some((s) => s.id === t.id)), ...mineOnly];
};

/** Enregistrement : formes d'avant et formes envoyées, des sortes enregistrées seulement. */
export interface SavedShapes {
  before: readonly Shape[];
  after: readonly Shape[];
}

/**
 * Carte reçue (`now`), avec les enregistrements récents (dans l'ordre) qu'elle ne montre pas encore.
 * Carte provisoire sans aucune forme des sortes enregistrées : celles d'avant l'envoi sont reprises
 * aussi, sinon seules les nouvelles resteraient. S'il y en a, la carte est complète : ce qui y manque
 * a été supprimé ailleurs.
 */
export const withSaved = (saves: readonly SavedShapes[], now: readonly Shape[]): Shape[] =>
  saves.reduce<Shape[]>((shapes, s) => {
    const styles = new Set([...s.before, ...s.after].map((x) => x.style));
    const known = now.some((x) => styles.has(x.style)) ? shapes : withKnownShapes(s.before, shapes);
    return mergeShapes(s.before, s.after, known) ?? known;
  }, [...now]);

/** Combien d'enregistrements, depuis le premier, la carte reçue montre déjà. */
export const seenSaves = (saves: readonly SavedShapes[], now: readonly Shape[]): number => {
  for (let count = saves.length; count > 0; count--) {
    const expected = withSaved(saves.slice(0, count), now);
    if (expected.length === now.length && expected.every((s) => now.some((t) => identical(s, t)))) return count;
  }
  return 0;
};
