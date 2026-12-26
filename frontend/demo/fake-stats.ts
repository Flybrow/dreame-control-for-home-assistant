// Statistiques longue durée fictives de la démo (graphique d'activité de l'onglet Entretien).

/** Nettoyages par semaine, les douze dernières (quatre fois plus par mois) : inventés, les mêmes à chaque visite. */
const CLEANINGS = [4, 5, 3, 5, 6, 4, 5, 7, 5, 4, 6, 3];

/** Un nettoyage, dans l'unité demandée par l'interface (m², minutes, nombre). */
const PER_CLEANING: Record<string, number> = { total_cleaned_area: 33, total_cleaning_time: 40, cleaning_count: 1 };

/** Réponse à `recorder/statistics_during_period` : douze périodes consécutives jusqu'à aujourd'hui. */
export const fakeStatistics = (ids: string[], period: unknown) =>
  Object.fromEntries(
    ids.map((id) => [
      id,
      CLEANINGS.map((count, i) => {
        const ago = CLEANINGS.length - 1 - i;
        const start = new Date();
        start.setHours(0, 0, 0, 0);
        if (period === "month") start.setMonth(start.getMonth() - ago, 1);
        else start.setDate(start.getDate() - ((start.getDay() + 6) % 7) - 7 * ago);
        const change = count * (period === "month" ? 4 : 1) * (PER_CLEANING[id.replace("sensor.robot_", "")] ?? 0);
        return { start: start.getTime(), change };
      }),
    ]),
  );
