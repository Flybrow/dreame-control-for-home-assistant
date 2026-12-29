// Déclaration de nos éléments : `@customElement("dc-…")`, comme le décorateur de Lit, sauf
// qu'un élément déjà déclaré est laissé tel quel. Après une mise à jour sans rechargement
// complet, une page peut charger le bundle une deuxième fois (adresse avec une autre empreinte) :
// le déclarer de nouveau lèverait une erreur et casserait la page. L'ancienne version reste
// active jusqu'au rechargement proposé.

export const customElement =
  (tag: string) =>
  (ctor: CustomElementConstructor): void => {
    if (!customElements.get(tag)) customElements.define(tag, ctor);
  };
