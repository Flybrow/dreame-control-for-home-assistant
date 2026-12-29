// Onglets de la vue (sections) et variantes d'affichage.

import type { StringKey } from "../i18n";
import { mdiBroom, mdiCalendarClock, mdiCog, mdiHistoryTab, mdiMapMarkerPath, mdiWrench } from "../icons";

export type Section = "clean" | "edit" | "schedules" | "settings" | "maintenance" | "history";
export type Variant = "full" | "map" | "compact";

/** `admin` : réservé aux administrateurs (édition de la carte, automatisations de Home Assistant). */
export const SECTIONS: Array<{ id: Section; label: StringKey; icon: string; tag: string; admin?: boolean }> = [
  { id: "clean", label: "section_clean", icon: mdiBroom, tag: "dc-clean-section" },
  { id: "edit", label: "section_edit", icon: mdiMapMarkerPath, tag: "dc-editor-section", admin: true },
  { id: "schedules", label: "section_schedules", icon: mdiCalendarClock, tag: "dc-schedules-section", admin: true },
  { id: "settings", label: "section_settings", icon: mdiCog, tag: "dc-settings-section" },
  { id: "maintenance", label: "section_maintenance", icon: mdiWrench, tag: "dc-maintenance-section" },
  { id: "history", label: "history", icon: mdiHistoryTab, tag: "dc-history-section" },
];
