// Choix retenus par le navigateur d'une visite à l'autre (robot affiché, verrou de la carte…).
// Stockage bloqué (cookies refusés par le navigateur) : y accéder lève une erreur, qui
// empêcherait la page de s'afficher. Rien n'est alors retenu, tout le reste fonctionne.

export const readStored = (key: string): string | null => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};

export const writeStored = (key: string, value: string): void => {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Bloqué ou plein : le choix dure le temps de la page.
  }
};

export const removeStored = (key: string): void => {
  try {
    localStorage.removeItem(key);
  } catch {
    // Bloqué : rien n'y a été écrit.
  }
};
