// Programmations qui attendent que la maison soit vide : leurs conditions sont vérifiées de
// nouveau au moment de partir (étape « dc:recheck », copie des conditions de l'automatisation).

import { objectList, RECHECK_ALIAS } from "./automation-model";
import { isExtraConditionAlias } from "./schedule-rules";

type Item = Record<string, any>;

/** Lancement à la main (« Lancer maintenant ») : HA n'y donne pas de déclencheur. */
const MANUAL_RUN_TEMPLATE = "{{ trigger is not defined or trigger.platform is none }}";

const isOurs = (c: Item) => typeof c.alias === "string" && c.alias.startsWith("dc:");

/** Ce qui se revérifie : les conditions du Planning actives, sauf les jours (ceux du déclencheur). */
const toRecheck = (conditions: readonly Item[]): Item[] => conditions.filter((c) => isOurs(c) && c.alias !== "dc:days" && c.enabled !== false);

/** Même condition, quel que soit l'ordre de ses clés ; son interrupteur est à part. */
const sameCondition = (a: Item, b: Item): boolean => {
  const text = ({ enabled: _, ...c }: Item) => JSON.stringify(Object.entries(c).sort(([x], [y]) => (x < y ? -1 : 1)));
  return text(a) === text(b);
};

/** Bloc de la forme écrite ici : ces clés-là, actif. */
const plain = (c: Item | undefined, kind: string, keys: readonly string[]): c is Item =>
  c?.condition === kind && c.enabled !== false && Object.keys(c).every((k) => k === "condition" || k === "enabled" || keys.includes(k));

/**
 * Relit l'étape : nos copies (`ours`) et les conditions ajoutées dans l'éditeur de HA (`added`).
 * undefined : sa forme a changé dans HA, l'éditeur simple ne saurait pas la réécrire.
 */
export const readRecheck = (step: Item): { ours: Item[]; added: Item[] } | undefined => {
  const [manual, again, ...rest] = objectList(step.conditions) ?? [];
  if (!plain({ ...step, enabled: true }, "or", ["alias", "conditions"]) || rest.length) return undefined;
  if (!plain(manual, "template", ["value_template"]) || manual.value_template !== MANUAL_RUN_TEMPLATE) return undefined;
  const list = plain(again, "and", ["conditions"]) ? objectList(again.conditions) : undefined;
  return list && { ours: list.filter(isOurs), added: list.filter((c) => !isOurs(c)) };
};

/**
 * Étape à écrire juste après l'attente, qui peut durer des heures : l'étage, « pas deux fois » et
 * les conditions du Planning (les jours, eux, sont ceux du déclencheur). Lancée à la main, la
 * programmation saute ses conditions : celles-ci aussi.
 * @param conditions conditions telles qu'elles sont écrites en tête d'automatisation
 * @param previous étape actuelle : ce qui y a été ajouté ou désactivé dans HA est gardé
 */
export const recheckActions = (conditions: readonly Item[], previous?: Item): Item[] => {
  const { ours = [], added = [] } = (previous && readRecheck(previous)) ?? {};
  // Repère numéroté (« dc:if:numeric:0 ») : il peut désigner maintenant une autre condition.
  const isOff = (c: Item) => ours.some((o) => o.enabled === false && o.alias === c.alias && (!isExtraConditionAlias(c.alias) || sameCondition(o, c)));
  const again = [...toRecheck(conditions).map((c) => (isOff(c) ? { ...c, enabled: false } : c)), ...added];
  if (!again.length) return [];
  const step = {
    alias: RECHECK_ALIAS,
    condition: "or",
    conditions: [
      { condition: "template", value_template: MANUAL_RUN_TEMPLATE },
      { condition: "and", conditions: again },
    ],
  };
  return [previous?.enabled === undefined ? step : { ...step, enabled: previous.enabled }];
};

/**
 * La vérification d'après l'attente ne suit plus les conditions de l'automatisation : l'une
 * d'elles a été modifiée ou désactivée dans l'éditeur de HA depuis le dernier enregistrement, ou
 * la programmation date d'avant cette vérification. À réenregistrer.
 */
export const recheckOutdated = (config: Item | undefined): boolean => {
  const actions = objectList(config?.actions ?? config?.action) ?? [];
  const step = actions.find((a) => a.alias === RECHECK_ALIAS);
  const waits = actions.some((a) => a.alias === "dc:wait_away" && a.enabled !== false);
  if (step ? step.enabled === false : !waits) return false;
  const copies = step ? readRecheck(step)?.ours : [];
  if (!copies) return false;
  // Copie désactivée dans HA, à part : un choix, gardé à l'enregistrement.
  const off = copies.filter((c) => c.enabled === false).map((c) => c.alias);
  const active = (list: Item[]) => list.filter((c) => !off.includes(c.alias));
  const expected = active(toRecheck(objectList(config?.conditions ?? config?.condition) ?? []));
  const written = active(copies);
  return expected.length !== written.length || expected.some((c) => !written.some((w) => sameCondition(c, w)));
};
