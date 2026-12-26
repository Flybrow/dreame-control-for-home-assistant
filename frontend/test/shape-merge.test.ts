// Éditeur de carte : modifications en cours reportées sur la carte actuelle (changée entre-temps
// dans l'appli Dreame ou sur un autre écran).

import { describe, expect, it } from "vitest";
import { rectAround, translate, type Shape } from "../src/map/shapes";
import { mergeShapes, seenSaves, withKnownShapes, withSaved } from "../src/views/shape-merge";

const noGo = (x: number) => rectAround(x, 0, 1000, "no-go");
const named = (id: string, label: string, x = 0): Shape => ({ ...rectAround(x, 0, 1000, "cleaning-zone"), id, label, meta: { angle: 0, show: 0 } });
/** La même carte reçue plus tard : mêmes formes, nouveaux identifiants (sauf les zones de nettoyage). */
const received = (shapes: Shape[]) => shapes.map((s) => (s.style === "cleaning-zone" ? { ...s } : { ...s, id: `r${s.id}` }));
const xs = (shapes: Shape[] | undefined) => shapes?.map((s) => (s.points[0] + s.points[2]) / 2);

describe("enregistrements déjà montrés par la carte", () => {
  const [a, b, c] = [noGo(1000), noGo(3000), noGo(5000)];
  const saves = [{ before: [a], after: [a, b] }, { before: [a, b], after: [a, b, c] }];

  it("comptés depuis le premier ; aucun sur la carte d'avant ou provisoire", () => {
    expect(seenSaves(saves, received([a]))).toBe(0);
    expect(seenSaves(saves, [])).toBe(0);
    expect(seenSaves(saves, received([a, b]))).toBe(1);
    expect(seenSaves(saves, received([a, b, c]))).toBe(2);
  });

  it("ajout annulé par le suivant : la carte ne l'a pas montré, mais montre bien les deux", () => {
    expect(seenSaves([saves[0], { before: [a, b], after: [a] }], received([a]))).toBe(2);
  });

  it("forme recalée par le robot : vue", () => {
    expect(seenSaves([saves[0]], received([a, translate(b, 30, 0)]))).toBe(1);
  });
});

describe("modifications reportées sur la carte actuelle", () => {
  const [a, b, c] = [noGo(1000), noGo(3000), noGo(5000)];
  const base = [a, b, c];

  it("rien n'a changé ailleurs : exactement ce qui est affiché, dans le même ordre", () => {
    const mine = [translate(a, 100, 0), c, noGo(7000)];
    expect(mergeShapes(base, mine, received(base))).toEqual(mine);
  });

  it("ajouté, déplacé ou supprimé ailleurs : gardé, à côté de mes modifications", () => {
    const theirs = received([a, translate(b, 200, 0), noGo(9000)]);
    // Ici : une zone déplacée et une autre ajoutée ; b et c n'ont pas été touchées.
    expect(xs(mergeShapes(base, [translate(a, 100, 0), b, c, noGo(7000)], theirs))).toEqual([1100, 3200, 9000, 7000]);
    expect(xs(mergeShapes(base, [b, c], theirs))).toEqual([3200, 9000]);
  });

  it("même forme modifiée des deux côtés : rien n'est choisi à la place de l'utilisateur", () => {
    expect(mergeShapes(base, [translate(a, 100, 0), b, c], received([translate(a, 0, 300), b, c]))).toBeUndefined();
    expect(mergeShapes(base, [translate(a, 100, 0), b, c], received([b, c]))).toBeUndefined();
    // Zones de nettoyage : suivies par leur identifiant.
    const sofa = named("sofa01", "Canapé");
    const elsewhere = [named("sofa01", "Salon")];
    expect(mergeShapes([sofa], [named("sofa01", "Coin télé")], elsewhere)).toBeUndefined();
    expect(mergeShapes([sofa], [], elsewhere)).toBeUndefined();
    expect(mergeShapes([sofa], [sofa], elsewhere)).toEqual(elsewhere);
  });

  it("même modification des deux côtés, ou déjà enregistrée par un premier essai : une seule fois", () => {
    const moved = translate(a, 100, 0);
    const added = noGo(7000);
    expect(xs(mergeShapes(base, [moved, b, c, added], received([moved, b, c, added])))).toEqual([1100, 3000, 5000, 7000]);
  });

  it("deux zones de nettoyage créées au même endroit sur deux écrans : les deux gardées", () => {
    expect(mergeShapes([], [named("table1", "Table")], [named("sofa01", "Canapé")])!.map((s) => s.label)).toEqual(["Canapé", "Table"]);
  });

  it("type d'un tapis changé depuis la liste pendant son déplacement : pas un conflit", () => {
    const carpet = (type: number): Shape => ({ ...rectAround(0, 0, 1000, "carpet"), meta: { carpetId: 7, ellipse: 0, carpetType: type } });
    const before = carpet(5);
    const moved = translate(before, 100, 0);
    expect(mergeShapes([before], [moved], [carpet(6)])).toEqual([moved]);
  });

  it("supprimée ici et plus à sa place : conflit seulement si elle a pu être déplacée ailleurs", () => {
    expect(mergeShapes(base, [b, c], received([translate(a, 300, 0), b, c]))).toBeUndefined();
    // Supprimée des deux côtés ; une forme d'une autre sorte, ou ajoutée aussi ici, n'y change rien.
    expect(xs(mergeShapes(base, [b, c], received([b, c, rectAround(0, 0, 1000, "no-mop")])))).toEqual([3000, 5000, 0]);
    const added = noGo(9000);
    expect(xs(mergeShapes(base, [b, c, added], received([b, c, added])))).toEqual([3000, 5000, 9000]);
  });

  describe("forme réglée ailleurs, ou numérotée par le robot, à la même place", () => {
    const sofa: Shape = { ...rectAround(0, 0, 1000, "furniture"), meta: { type: 4, angle: 0, furnitureId: -1 } };
    const theirs: Shape = { ...sofa, id: "r1", meta: { type: 4, angle: 90, furnitureId: 12 } };

    it("pas touchée ici : la leur ; déplacée ici : ma place, leurs réglages ; supprimée ici : supprimée", () => {
      expect(mergeShapes([sofa], [sofa], [theirs])).toEqual([theirs]);
      const moved = translate(sofa, 200, 0);
      expect(mergeShapes([sofa], [moved], [theirs])).toEqual([{ ...theirs, id: sofa.id, points: moved.points }]);
      expect(mergeShapes([sofa], [], [theirs])).toEqual([]);
    });

    it("réglée des deux côtés : pareil, gardée ; autrement, conflit", () => {
      expect(mergeShapes([sofa], [{ ...sofa, meta: theirs.meta }], [theirs])).toEqual([theirs]);
      expect(mergeShapes([sofa], [{ ...sofa, meta: { type: 7, angle: 0, furnitureId: -1 } }], [theirs])).toBeUndefined();
    });
  });

  it("forme recalée par le robot sur ses cases de 5 cm : la même, pas une de plus", () => {
    expect(xs(mergeShapes([], [a], received([translate(a, 30, -20)])))).toEqual([1030]);
    // Petit déplacement fait ici : envoyé quand même.
    expect(xs(mergeShapes([a], [translate(a, 30, 0)], received([a])))).toEqual([1030]);
  });

  it("zone de nettoyage déjà gardée par un premier essai, renommée depuis : une seule, avec le dernier nom", () => {
    expect(mergeShapes([], [named("sofa01", "Coin télé")], [named("sofa01", "Canapé")])!.map((s) => s.label)).toEqual(["Coin télé"]);
  });

  it("enregistrements récents rejoués sur la carte reçue, à jour ou non", () => {
    const [added, moved] = [noGo(7000), translate(b, 300, 0)];
    const saves = [
      { before: received([a, b]), after: [a, moved, added] },
      { before: received([a, moved, added]), after: [moved, added, c] },
    ];
    for (const map of [[a, b], [a, moved, added], [moved, added, c]]) {
      expect(xs(withSaved(saves, received(map)))!.sort()).toEqual([3300, 5000, 7000]);
    }
    // Changé ailleurs entre-temps : la carte reçue fait foi pour cette forme.
    expect(xs(withSaved(saves.slice(0, 1), received([a, translate(b, 0, 900)])))).toEqual([1000, 3000]);
    expect(withSaved([], [a])).toEqual([a]);
  });

  it("carte provisoire sans aucune zone : pas une suppression ; les zones de nettoyage, gardées par HA, si", () => {
    const wall: Shape = { ...rectAround(0, 0, 1000, "wall"), kind: "line" };
    const start = [a, wall, named("sofa01", "Canapé")];
    expect(withKnownShapes(start, [])).toEqual([a, wall]);
    // Une autre zone du même genre est là : celle qui manque a bien été supprimée.
    const other = noGo(9000);
    expect(withKnownShapes(start, [other])).toEqual([other, wall]);
  });
});
