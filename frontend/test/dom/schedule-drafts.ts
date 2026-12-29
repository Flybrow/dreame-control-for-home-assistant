// Déclencheurs et conditions d'essai du Planning, encore à compléter (entité et état vides).

import type { ExtraCondition, ExtraTrigger } from "../../src/views/schedule-rules";

export const newTrigger = (kind: ExtraTrigger["kind"]): ExtraTrigger =>
  kind === "away" ? { kind, minutes: 10 } : { kind, entity: "", to: "", minutes: 0 };

export const newCondition = (kind: ExtraCondition["kind"]): ExtraCondition => {
  switch (kind) {
    case "state":
      return { kind, entity: "", state: "", not: false };
    case "numeric":
      return { kind, entity: "", above: null, below: null };
    case "time":
      return { kind, after: "08:00", before: "20:00" };
    default:
      return { kind, entity: "" };
  }
};
