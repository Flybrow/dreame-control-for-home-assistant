# Dreame Control features

[![English](https://img.shields.io/badge/lang-English-blue)](FEATURES.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-lightgrey)](FEATURES.fr.md)

Everything the integration does, tab by tab. For installation and known
limits, see the [README](README.md).

> Some features depend on the robot model (mopping, washing station, camera,
> carpet recognition…). They only show up if your robot has them.

## Contents

1. [Installation and connection](#1-installation-and-connection)
2. [Where to show Dreame Control](#2-where-to-show-dreame-control)
3. [Control tab](#3-control-tab)
4. [The live map](#4-the-live-map)
5. [Map & zones tab](#5-map--zones-tab)
6. [Schedules tab](#6-schedules-tab)
7. [Settings tab](#7-settings-tab)
8. [Care tab](#8-care-tab)
9. [History tab](#9-history-tab)
10. [Errors, warnings and obstacles](#10-errors-warnings-and-obstacles)
11. [Notifications](#11-notifications)
12. [Voice commands (Assist)](#12-voice-commands-assist)
13. [Backup to a file](#13-backup-to-a-file)
14. [Switching from Dreame Vacuum](#14-switching-from-dreame-vacuum)
15. [Home Assistant entities](#15-home-assistant-entities)
16. [Actions for your automations](#16-actions-for-your-automations)
17. [Events](#17-events)
18. [Integration options](#18-integration-options)
19. [Safe changes](#19-safe-changes)
20. [Comfort and accessibility](#20-comfort-and-accessibility)
21. [Good to know](#21-good-to-know)

---

## 1. Installation and connection

- **All-in-one**: a single integration to install (through the Home Assistant
  Marketplace, or HACS on version 2026.10); the robot driver is included.
- **Accounts**: Dreamehome, Xiaomi Home, MOVAhome, TROUVER, or **local
  connection** (robots of the Xiaomi Home app only: IP address and token;
  without an account, the map is not available).
- **Setup assistant**: region and verification code or captcha for Xiaomi
  accounts, choice of the robot among the account's devices, robot name,
  notification types, native map style (colours, icons, hidden elements,
  square map, low resolution), prefer the cloud (Xiaomi);
  **re-authentication** if the account gets signed out.
- **Import from Dreame Vacuum**: if Dreame Vacuum is already installed, the
  robot is taken over with its credentials and options, nothing to type
  (choice of the robot when there are several).
- **Side by side**: Dreame Control can run next to Dreame Vacuum while you try
  it.
- **Several robots** at once, with a robot selector.
- **Diagnostics** downloadable from the device page, to attach to a problem
  report. Passwords and tokens are hidden, and the map is only described in
  figures: no floor plan, no room or zone names.

## 2. Where to show Dreame Control

### Sidebar panel
A **Dreame Control** entry in the Home Assistant sidebar, with six tabs:
Control, Map & zones, Schedules, Settings, Care, History. On a large
screen, the status cards are on the left and the floor map on the right; on a
phone, everything fits in one column, map first. *Map & zones* and *Schedules*
are shown to administrators only.

### Dashboard card (`custom:dreame-control-card`)
Set up in the visual editor:
- **Robot** shown by default;
- **Layout**: full (map and all tabs), compact (map and main buttons) or map
  only;
- **Tabs** to show (empty = all);
- **Height** (for example `600px`, empty = automatic);
- **Robot selector**: chips to switch robots (only when there are several).

On the card, **foldable sections** (cleaning settings, schedules…) sit in a
clickable box with a round chevron, so you spot them at a glance.

### Compact tile (`custom:dreame-control-tile-card`)
- Icon, name (customisable when there is a single robot) and a **status
  line**: current room, cleaned area, ⚡ while charging.
- **Buttons of your choice**: Start / Pause, Stop, Dock, Locate (sound).
- A tap opens the **full view in a dialog**.
- Robot menu on the name (when there are several).

## 3. Control tab

### Status cards
- **Robot** seen from above, surrounded by a **battery ring** that spins while
  cleaning and pulses while charging; state and battery.
- **Agenda**: next scheduled cleaning (Home Assistant schedules, even changed in
  HA, from their set time, and robot schedules; same value as the "Next cleaning"
  sensor) and last cleaning.
- **Care**: "all good", or the current alerts (robot error, consumables
  below the chosen threshold, station: clean water tank empty or missing,
  dirty water tank full, dust bag to check, detergent low).
- **Progress** of the current cleaning: area, time, percentage, estimated
  area left, **finished rooms ticked ✓** (tracked by Home Assistant even with
  no page open, and kept while the robot recharges or washes its mops) and
  current room marked. With **several passes** requested from Home Assistant
  (Dreame Control, schedule, automation, Assist): "Pass 2/3" for a single
  room, "3 passes" for several, and a percentage that keeps moving during the
  later passes (estimated from time, 99 % at most before the real end, never
  going back). Cleaning started elsewhere (Dreame app…) whose area no longer
  grows: "Extra pass in progress".

### Commands
- **Start / Resume, Pause, Stop, Dock**: greyed out when the action makes no
  sense, "Dock" hidden when the robot is already there. While the robot
  recharges in the middle of a cleaning, **Resume** and **Stop** stay
  available; picked rooms or zones replace the task, after a confirmation.
- **Locate (sound)**: the robot plays a sound (tile button).

### Cleaning modes
- **Full**: the whole map.
- **Rooms**: tap rooms on the map or in the list; the tap order is the
  cleaning order.
- **Zone**: up to **5 rectangles** to add, move and resize on the map. **Tap a
  named cleaning zone, a piece of furniture or a rug**: the zone around it is
  created (tap it again to remove it). Below "Add zone", the **list of zones,
  furniture and rugs** (zones by name, then type and room) lets you tick them too.
- **Point**: tap the map, adjust the marker, then **Go here** or **Clean
  around** (during a cleaning, you confirm it will be replaced).

### Cleaning settings
The everyday settings are right below the commands, depending on the model:
**passes** (1 to 3, first), suction, CleanGenius and its mode, mode, water, mop
humidity, route, mopping type. All the others are in the Settings tab.
- **Passes** for rooms, zones and "Clean around". In a full cleaning, several
  passes clean all the rooms of the floor shown, in their order (the robot does
  not repeat a full cleaning; areas outside rooms are not cleaned), as a note
  below the setting reminds you.
- On the dashboard card, the section folds and its title sums up the chosen
  settings ("Passes 2× · …").

### Shortcuts
Shortcuts created in the Dreame app: **start**, **rename**, **delete**
(rename and delete: administrators).

### Remote control
Manual driving: hold and drag the button (up / down to move forward / back,
left / right to turn), or use the **keyboard**: arrows, or W A S D (Z Q S D on
AZERTY). Release to stop.

## 4. The live map

### Display
- **Robot gliding smoothly** from one position to the next **along the points
  of its path** (turns, U-turns), facing where it goes, **path** and
  **area already cleaned** (translucent band), coloured rooms with their names,
  dock, smoothed outlines.
- **Destination** of a running "Go here" or spot cleaning.
- **Status overlay** on the dashboard card's map: state, battery, m², minutes
  and percentage. In the panel, the name of the map shown.
- **2D or 3D view**.
- **Native map**: the image drawn by the integration (Dreame app style), with
  the animated robot, its path, the selection and the zones on top; cross-fade
  between both displays.
- **Current room** marked with a dot; during a room cleaning, the other rooms
  are dimmed.
- No-go zones, no-mop zones, virtual walls, carpets, thresholds (passable or
  not), ramps, furniture, detected obstacles. Curtains and low-lying areas:
  shown on the native map.
- Warning when the map is no longer refreshed (automatic retry).

### Navigation
- **Zoom** with pinch or mouse wheel, **pan** with a finger or the mouse. On
  the dashboard card and on phones: two fingers to pan and Ctrl + wheel to
  zoom, so the page still scrolls; zones, furniture and other shapes always
  move with one finger.
- **Locate the robot** (tap again: whole map).
- **Lock the map** (no accidental moves).
- On the dashboard card, these buttons fold into a **menu button**; a dot shows
  when a setting is on.
- The lock, 3D and native map choices are **remembered** per robot and per
  browser.

### Long press (or right click) on the map
- **Clean this room**;
- **Add to selection**;
- **Room settings**;
- **Go here** / **Clean around** this point;
- **The Wi-Fi router is here** (models with a Wi-Fi map, administrators).

If a cleaning is running, these actions ask to confirm that they replace it.

## 5. Map & zones tab

Reserved to **administrators**, like the actions that change the map.

Two collapsible sections, one open at a time, each with a short explanation:
**Zone management** (open on arrival, on no-go zones), what you draw on the map
then save; **Map management** (rooms, maps, background image to save; the
other actions apply right away). Each section reopens its last tool; when both
are collapsed, the map shows what the robot has, with nothing editable.

### Zone editor
- **No-go zones**, **no-mop zones** and **virtual walls**: add, move, resize,
  delete.
- **Carpets** and **thresholds** (supported models).
- **Cleaning zone** (all robots): a **name** is asked when adding one (unique
  on the device, ignoring accents and case), then the rectangle is moved and
  resized on the map. The tool's list lets you rename each zone and, with the
  **eye**, show its name on the map (hidden by default). Kept in Home Assistant,
  shown on all your screens; the robot does not know about them. A zone is
  started by tapping it (Zone mode), from its **button** "Clean `<name>`" (one
  entity per zone, created, renamed and removed with it; unavailable when the
  zone is on another floor than the robot's), a **schedule** ("Named zones"),
  **Assist** ("Clean the sofa zone") or the
  **`dreame_control.vacuum_clean_named_zone`** action (zone names, passes). The
  former furniture kept in Home Assistant becomes named zones after its type
  ("Dining table"). The zones of **other maps**
  (another floor, or a map that was replaced or deleted) are listed below and
  can be deleted there: as long as they exist, their names stay taken.
- **Furniture** (robots that handle it: beds, sofas, tables, toilet, food bowl,
  fridge, washing machine, wardrobe…) and **curtains** (experimental, asks for confirmation).
- **Save** or **discard changes**; warns if you leave the tab, the page or the
  window without saving.
- **Previous versions** of no-go zones, no-mop zones and walls: each save
  keeps the previous version in Home Assistant (30 versions), **restored**
  after confirmation; only those of the floor shown are offered, when it is the
  one selected on the robot.

### Rooms
- **Rename**, **split** (place the cut line), **merge** two neighbouring rooms.
- **Hide** a room; hidden rooms are listed to show them again.
- **Room type** (kitchen, bedroom…), **floor type** (wood, tile) and **plank
  direction**.
- **Per-room settings** (depending on the model): suction, water, passes,
  mode, route; for mopping: humidity, route, pressure, temperature and mop
  type (models that change mops by themselves). They
  need **customised cleaning** turned on, offered in the same place, like the
  choice of the active map.
- **Cleaning order**: "Set the order", then tap the rooms in the order you
  want, on the map or in the list; the numbers show as you go.

### Carpets (models that recognise them)
For each carpet, detected by the robot or drawn: **type** (medium pile, low pile, carpet, thin floor
mat) and **how to clean it** (default, avoid, adapt, remove the mop, vacuum and
mop, ignore…).

### Maps
- **Several floors**: choose the active map.
- **Recovery versions** kept by the robot, **previewed on the map** before
  restoring.
- **Rename** or **delete** a map (the confirmation names the schedules of that
  map, from Home Assistant or the robot, that will no longer run).
- **New mapping**, fast or full.
- After a mapping: **keep the new map** or **go back to the old one**.
- **Wi-Fi coverage map** (green = excellent → red = poor) with the **router
  position**, which you can set (long press on the map).

### Background image
- A **plan of your home** (PNG, JPEG, GIF, WebP, SVG) shown on the map, **per
  floor**, at the **opacity** you choose, on all your screens.
- **Adjust**: drag the centre handle (position), pull a corner (size), quarter turn or
  fine **rotation**, **fit to map**.
- Kept in Home Assistant: the robot does not see it. Very large images are
  scaled down (3,000 px per side at most).

## 6. Schedules tab

Two kinds of schedules, your choice: **Home Assistant** ones (the most options)
and the ones **stored in the robot** (like the Dreame app). Each has its
**collapsible section**, collapsed when the tab opens: its title gives the
number of schedules ("Home Assistant schedules (3)") and a short description
follows it.

The tab is reserved to **administrators**: Home Assistant reserves automation
configuration to them. Other household members see the next run in the Agenda
("Next cleaning" sensor).

### Home Assistant schedules

They are **real Home Assistant automations** (they are not stored in the
robot), filed under the "Dreame Control" category and label. The Schedules tab
also lists your other automations that drive this robot ("custom", to edit in
Home Assistant), with their triggers and conditions in plain words ("when Alarm
changes to Armed away", "if Battery > 30"…).

- **Time** and **days** (or every day), optional name.
- **More settings**: saves the schedule with what was entered, then opens its
  editor in Home Assistant (all its triggers, conditions and actions).
  **Triggers and conditions added in HA** stay shown in the Schedules tab
  ("Added in HA: …") and are kept as they are: the schedule is still edited here
  (time, days, rooms, settings…). Other changes made in HA (actions…) make it
  "custom", to edit in Home Assistant.
- **Named zones**: clean named cleaning zones of the floor (up to 5), referred
  to by name. A zone renamed or deleted since stays shown with a warning, to
  remove it.
- The triggers and conditions a Schedules-tab schedule already has stay
  editable here: other times, **when everyone leaves**, **when an entity
  changes state**, **entity state**, **numeric value**, **time range**,
  **workday**, **calendar free**. The set time can be removed when another
  trigger remains; the days then apply as a condition.
- **What**: full cleaning, rooms picked on the map, or zones. If a task is
  paused when the schedule runs (a return to base included), a full cleaning
  with one pass **resumes that task** instead of starting a new one, like the
  "Resume" button; rooms, zones or several passes do start a new cleaning.
- **Passes** (1 to 3) and **suction**. Full cleaning with several passes: all
  the rooms of the floor shown when saving, in their order (a full cleaning
  cannot be repeated); the schedule then only runs on that floor. After the
  rooms change, the Schedules tab shows it needs saving again.
- **Robot settings** applied just before cleaning, those your model offers:
  cleaning mode, water, CleanGenius, route, mop humidity and mopping type,
  carpet cleaning, carpet boost, customised per-room settings, cleaning
  sequence, max suction, edge and corner cleaning, mopping under furniture…
  ("Don't change" by default). They then stay on the robot; a setting that
  cannot be applied at that moment (mop removed…) does not stop the cleaning.
- **Presence**: always, **skip if someone is home**, or **wait until the
  house is empty** (for at most X hours; the floor, "Not twice a day" and the
  conditions chosen here are checked again when the robot is about to start). A
  condition changed later in the Home Assistant editor is only checked after the
  wait once the schedule has been saved again here: the Schedules tab says so.
  - By default, based on Home Assistant's **Home zone**: the people (person
    entities) at home, from their tracked devices.
  - **Entities of your choice**: people, trackers, presence, occupancy or
    motion sensors. The home is empty when none of them shows a presence; an
    unavailable entity counts as a presence.
  - The editor explains the rule and shows what detects a presence right now.
    A condition changed in Home Assistant is kept.
- **Not twice a day**: skip if already cleaned today (a start cancelled right
  away, 0 min and 0 m², does not count).
- **Enable / disable**, **run now**, **edit**, **delete**.
- **Open in the Home Assistant editor** to go further (actions, other
  triggers); an automation changed by hand outside this model is never
  rewritten.
- Reminder of the Home Assistant time zone when it differs from the device's.
- Several floors: a room or zone schedule (or a full one with several passes)
  only runs (or can be started by
  hand) when its map is selected; from another floor, only the time, days and
  options can be changed.
- Warns if you leave a changed schedule without saving it.
- **Changed elsewhere** while it is open (another screen, the Home Assistant
  editor): both changes are merged; if they touch the same thing, nothing is
  saved and a message says so.

### Robot schedules

Below the Home Assistant ones, the Schedules tab also lists the **schedules
stored in the robot**, the same as in the Dreame app (on models that have
them).

- **Time**, **every week** (days of your choice) or **once**.
- **What**: full cleaning, or rooms picked on the map (of the floor shown;
  from another floor, the rooms of a schedule cannot be changed).
- **Suction**, and **water** on models that set it (offered even when its
  setting is briefly unavailable, tank removed: the robot keeps it in its
  schedules). These are all the options the robot keeps in a schedule.
- **Turn on / off**, **create**, **edit**, **delete**.
- They run **even when Home Assistant is off**, at the robot's time (its time
  zone is shown when it differs from Home Assistant's). In exchange, no passes,
  zones, presence condition or settings before cleaning: use a Home Assistant
  schedule for those.
- Only the edited schedule changes: the others are sent back to the robot as
  they are, from its list read again just before. A schedule added or deleted
  meanwhile in the app is therefore respected.

## 7. Settings tab

### Robot settings
All the settings of your model, **grouped by theme** and with a **search
bar**:
- Do not disturb (hours, behaviour);
- Station (auto-empty, mop washing and drying…);
- Carpets (detection, boost, avoidance…);
- Cleaning (mode, suction, water, route, resume after charging…);
- Sound (volume, voice);
- Map (map saving, multi-floor, rotation…);
- Security & lights (child lock, lights…);
- Other.

**Station and robot actions** (depending on the model): auto-empty, self-clean,
drying, draining, empty the water tank, base self-repair and cleaning,
re-clean, reload shortcuts, back up the map. Sensitive actions ask for
confirmation.

### Notifications
Which devices receive notifications, which messages, the to-do list and the
wear threshold (see [Notifications](#11-notifications)).

### Voice commands
Reminder of the recognised sentences (see [Assist](#12-voice-commands-assist)).

### Backup
Export and import to a file (see [Backup](#13-backup-to-a-file)).

### Device
Read-only card: model, firmware, Wi-Fi network, **Wi-Fi signal** (in dBm, with
its quality), IP address, time zone, voice language.

### Switching from Dreame Vacuum
Replacement assistant (see [Switching](#14-switching-from-dreame-vacuum)).

## 8. Care tab

- **Consumables** (main brush, side brush, filter, mop, sensors, and depending
  on the model: dust bag, detergent, station filters…): coloured **wear bar**,
  **hours left**, **reset** after replacement (with confirmation).
- **Statistics**: total area, total time, number of cleanings, date of the
  first cleaning.
- **Activity**: chart of area, time or number of cleanings, **per week**
  (last 12 weeks) or **per month** (last 12 months).

## 9. History tab

- Cleanings **grouped by day** ("Today", "Yesterday", then the date).
- **Last 7 days totals**: cleanings, time, area.
- For each cleaning: type (full, rooms, zone, spot, mapping, cruising,
  shortcut, on demand), time, duration, area, completed or interrupted.
- **Who started it** and **who stopped it**: a person, a script, an
  automation, or the robot / the Dreame app. When the robot reports its state
  without the origin, only administrators see it (Home Assistant restricts the
  action log to them); otherwise it is left out.
- **Pauses** and **errors** met, translated, with their explanation.
- **Reason given by the robot**, **cleaning mode** (customised, CleanGenius…)
  and **rooms not reached** with their reason (closed door, passage too
  low…), on models that report them.
- **Starts cancelled right away** (0 min, 0 m²) folded behind a button.
- Tap a cleaning to see **its map and path**; "Live" goes back to the live map.

## 10. Errors, warnings and obstacles

- **Error banner**: explanation, **picture of the fix** ("How to fix") and
  useful actions.
- **Warnings** cleared in one tap.
- **Obstacles detected by AI** (camera models): type (cable, sock, pet waste,
  toy…), **photo**, and an **ignore** button for false detections, or stop ignoring
  (administrators).

## 11. Notifications

### On your phones (Home Assistant app)
- Choose the **recipients** among Home Assistant's notification services.
- **Cleaning finished**, with the cleaning's **map**.
- **Error**, with **Resume** (as long as a cleaning is in progress) and
  **Dock** buttons in the notification.
- **Worn consumable**, at the **chosen threshold**.
- The consumable to replace or to clean is added automatically to a **to-do
  list** (for example the shopping list).

### In Home Assistant
Persistent notifications (Home Assistant bell), 5 types chosen in the
options: cleaning finished, consumable, information (auto-empty skipped,
resume delayed by "Do not disturb"…), warning (including water tank almost
empty), error. On top of these: the draining result and a new map waiting for
your choice. Dismissing the warning also clears it on the robot. "Cleaning
finished" gives the end time, area and duration ("Finished at 15:43: 21 m² in
34 min."); the false end the robot sometimes reports when a cleaning starts
(0 m², 0 min) is not notified.

## 12. Voice commands (Assist)

In English and French, with the Home Assistant voice assistant, for the robots
**exposed to Assist** (*Settings → Voice assistants → Expose*; new vacuums are
exposed by default). Hide the robot there to leave these sentences to Home
Assistant or to your conversation agent:
- "Clean the kitchen", "Vacuum the living room and the kitchen twice" (up to 3
  rooms, with the number of passes);
- "Start the vacuum", "Stop the vacuum", "Send the vacuum back to the dock"
  (when it is the only vacuum exposed to Assist, whatever the brand).
- "Clean the sofa zone", "Nettoie la zone canapé": a named cleaning zone (the
  word "zone" is required), with the number of passes.
- Only the rooms of the selected map are recognised; a zone on another floor
  is refused with an explanation. Robot offline: the answer says so.

## 13. Backup to a file

Dreame Control's data is already part of Home Assistant backups. On top of
that:
- **Export** to a file: zones and walls, saved versions, schedules made in
  the Schedules tab, even completed in the Home Assistant editor (angled zones
  are straightened, after confirmation).
- **Import**: preview of the content before confirming, update without
  duplicates, zones refused if they come from another robot or another map.
  From another robot, only full-cleaning schedules are taken over. A schedule
  created again does not have the triggers and conditions added in the Home
  Assistant editor: a message says what was only restored in part. A schedule
  whose text contains a Home Assistant template (`{{ … }}`) is refused.

## 14. Switching from Dreame Vacuum

An assistant replaces Dreame Vacuum with Dreame Control without breaking what
you have:
- takes over the **entity IDs** (`vacuum.xxx`, `sensor.xxx`…) with their
  names, icons, areas, labels, voice aliases, categories, options (Assist
  exposure, units, precision), hidden or disabled state; and the device's
  name, area and labels;
- lists the **entities without an equivalent** before you confirm;
- **updates the schedules created by Dreame Control**: `dreame_vacuum.*` actions
  → `dreame_control.*`, `dreame_vacuum_*` events → `dreame_control_*`, renamed
  IDs;
- **never changes your other automations**: those to adapt are listed with the
  exact changes to make ("old → new") and a link to open them in Home Assistant;
- also lists those to check by hand (written in YAML, or going through the
  device);
- an interrupted switch (Home Assistant stopped) can be finished from the
  Settings tab;
- shows the automations still to adapt in the Settings tab ("Update the
  schedules" for Dreame Control's own); an interrupted update can be resumed
  from the same browser.

## 15. Home Assistant entities

All usable in your dashboards and automations.

| Type | Examples |
|---|---|
| **Vacuum** | state, start, pause, stop, dock, locate, suction power |
| **Sensors** | state, status, battery, charging, error, current room, progress, cleaning area and time, **next scheduled cleaning** (HA and robot schedules, with the schedule name), totals, cleaning count, first cleaning, cleaning history, wear and time left of each consumable, station, tanks and dust bag status, firmware |
| **Switches** | do not disturb, auto-empty, resume cleaning, child lock, customised cleaning, cleaning order, carpet recognition and boost, obstacle avoidance, map saving, multi-floor, mop washing and drying… |
| **Selects** | suction, water, mode, passes, route, auto-empty frequency, carpet sensitivity, selected map, map rotation; **per room**: name, order, visibility, suction, water, mode, passes, route, floor, mop |
| **Numbers** | volume, auto-empty area, drying time, brightness… |
| **Times** | start and end of "Do not disturb" and off-peak charging |
| **Buttons** | reset of each consumable, auto-empty, self-clean, drying, mapping, shortcuts, map backup, clear warning… |
| **Binary sensors** | charging, problem, maintenance… |
| **Cameras (images)** | live map, saved maps, Wi-Fi map |

## 16. Actions for your automations

Usable in automations and scripts (`dreame_control.*`):

| Category | Actions |
|---|---|
| Cleaning | `vacuum_clean_segment` (rooms), `vacuum_clean_zone`, `vacuum_clean_named_zone` (your named zones), `vacuum_clean_spot`, `vacuum_goto`, `vacuum_follow_path`, `vacuum_start_shortcut`, `vacuum_remote_control_move_step` |
| Maps | `vacuum_request_map`, `vacuum_select_map`, `vacuum_rename_map`, `vacuum_delete_map`, `vacuum_backup_map`, `vacuum_restore_map`, `vacuum_restore_map_from_file`, `vacuum_save_temporary_map`, `vacuum_discard_temporary_map`, `vacuum_replace_temporary_map` |
| Rooms | `vacuum_rename_segment`, `vacuum_merge_segments`, `vacuum_split_segments`, `vacuum_set_cleaning_sequence`, `vacuum_set_custom_cleaning`, `vacuum_set_segment_type`, `vacuum_set_hidden_segments`, `vacuum_set_floor_material`, `vacuum_set_mop_type` |
| Zones and objects | `vacuum_set_restricted_zone`, `vacuum_set_walls`, `vacuum_set_carpet_area`, `vacuum_set_carpet_type`, `vacuum_set_custom_carpet_cleaning`, `vacuum_set_threshold`, `vacuum_set_virtual_threshold`, `vacuum_set_furniture`, `vacuum_set_curtain`, `vacuum_set_predefined_points`, `vacuum_set_router_position` |
| Other | `vacuum_reset_consumable`, `vacuum_rename_shortcut`, `vacuum_delete_shortcut`, `vacuum_set_obstacle_ignore`, `vacuum_install_voice_pack`, `update` (refreshes a map camera) |
| Advanced | `vacuum_set_property`, `vacuum_call_action` (direct access to the robot's properties and actions) |

Home Assistant's standard actions work too: `vacuum.start`, `vacuum.pause`,
`vacuum.stop`, `vacuum.return_to_base`, `vacuum.locate`, and
`vacuum.clean_area`, which cleans by Home Assistant area once your areas are
linked to the robot's rooms (rooms of another floor than the selected one, or
map of a floor not received yet: the action fails and says so).

Those that change the map or the robot deeply (Maps except `vacuum_request_map`
and `vacuum_select_map`; renaming, merging, splitting, hiding rooms, room type
and floor type; Zones and objects except `vacuum_set_custom_carpet_cleaning`; shortcut
renaming and deletion, ignoring an obstacle, voice pack, Advanced), as well as the raw
`vacuum.send_command`, are reserved for administrators when a user calls them,
directly or through a script they run; automations can still use them. The
others (cleaning, room settings, consumables) stay open to anyone who
can call actions in Home Assistant, as do the integration's entities (selects,
buttons). The interface's other protections (below: lock, floor check, backup)
do not apply to actions.

## 17. Events

To trigger your own automations: `dreame_control_task_status` (start and end
of a task, with area and time), `dreame_control_error`,
`dreame_control_warning`, `dreame_control_information`,
`dreame_control_consumable`, `dreame_control_low_water`,
`dreame_control_drainage_status`.

## 18. Integration options

In *Settings → Devices & services → Dreame Control → Configure*:
- persistent notifications to show;
- with an account: **colours** and **icons** of the native map, elements to
  hide, **square** or **low-resolution** map;
- with a Xiaomi account: **prefer the cloud** over the local connection.

## 19. Safe changes

- **Administrators only** in the interface: map edits, the Schedules tab
  (Home Assistant reserves automation configuration to administrators; others
  see the next run in the Agenda), renaming or deleting a shortcut, ignoring an
  obstacle, notifications, backups and the switch.
- **One change at a time** per robot; refused at once when the robot is
  **offline**.
- **Command refused** by the robot, or left unanswered: it fails and says so, in
  the interface as well as for the Home Assistant actions and entities. An
  automation stops at that step, unless it has `continue_on_error: true`.
- **Floor checked**: if the map changes while editing, the edit is dropped
  rather than written to the wrong map.
- **Changed elsewhere** while editing (Dreame app, another screen): zones and
  furniture added or moved elsewhere are kept; if the same one changed on both
  sides, nothing is sent and a message says so.
- **Map backup** by the robot before a merge, a split, a restore or saving
  carpets, thresholds, furniture and curtains (when the model allows it); if it
  fails, you choose whether to go on.
- **Confirmation** before irreversible actions (deleting a map, new mapping).
- **Refused during a cleaning**: deleting or switching maps, new mapping,
  restore, merge, split, renaming a room, saving carpets.
- **Angled zones** (drawn in the Dreame app): saving straightens them, after
  confirmation. A saved version of such a map only keeps their straight rectangle:
  a message says so before restoring it.
- Zones, walls and renames: "Saved" is only shown once the robot
  acknowledges; otherwise "sent, not yet confirmed" (carpets, thresholds,
  furniture and curtains: the robot does not acknowledge them).

## 20. Comfort and accessibility

- **Native Home Assistant style**: theme colours, light or dark.
- Designed for **phone**, **wall tablet** and **desktop**.
- **6 languages** for the interface: English, French, German, Spanish,
  Italian, Dutch (notifications and voice commands: English and French).
  Entity, setting and error names: **40 languages**.
- **Lightweight**: only your language is downloaded, less used tabs load the
  first time they are opened.
- **Haptic feedback** (long press, room pick, toggles), following the
  "Vibrate" setting of your profile.
- **Reduced motion** when your system asks for it.
- **Wall tablet**: the map pauses when the tab is hidden and resumes as soon as
  it is back.
- **After an update**, an already open page offers to reload (the notice can be
  closed).
- **Keyboard** friendly (remote control, menus, Escape to close).

## 21. Good to know

- **Live map rate**: the cloud sends a new robot position every ~2.5–4 s
  (Xiaomi accounts), with the points of the path travelled in between; the
  robot follows them from one position to the next, about one position behind
  reality (~3 s), like the app.
- **Dreame, Mova and Trouver accounts: server address**: asked to your network's
  DNS, like any other address. A local address given by that DNS (local cloud,
  Pi-hole, AdGuard) is used as is. The server certificate is checked in every
  case.
- **Home Assistant started without Internet**: with an account, the integration
  waits and retries by itself, even when the robot is controlled locally
  (Xiaomi); the robot is back less than two minutes after the Internet. An outage
  later on does not block a robot controlled locally: only the map and the
  history wait.
- **Account refused** (password changed…): Home Assistant asks you to sign in
  again. Meanwhile, a robot controlled locally stays usable, without its map,
  even after a Home Assistant restart (unless "Prefer the cloud" is on). If it
  was off at that moment: sign in to the account again, or reload the
  integration once the robot is on.
- **Progress with several passes**: the robot reports the *distinct* area
  cleaned and does its passes room by room; during a room's extra passes, the
  area no longer grows. Dreame Control keeps the number of passes requested
  when the cleaning was started from Home Assistant and measures that time
  without area growth; the percentage works out the work done from it (an
  extra pass counted as about 0.6 times the first one). It is an estimate: it
  can reach 99 % a little before the end, or announce the next pass while the
  robot is finishing the corners. The number of passes is not known for a
  cleaning started from the Dreame app, nor after Home Assistant restarts
  during a cleaning (the rooms already finished are then forgotten too).
- **Recovery maps**: most robots keep only 3 versions, each map change pushes
  out the oldest one. Zones and walls are also saved in Home Assistant (30
  versions).
- **Notifications**: if Dreame Vacuum is installed too, both integrations send
  notifications; turn them off in the options of one of them. An error already
  present when Home Assistant starts is not notified, and the "auto empty not
  performed (Do not disturb)" information is only reported when it happens.
- **Protected map changes**: admins only, in the Dreame Control interface and
  for the Home Assistant actions that change the map or the robot deeply
  (`dreame_control.vacuum_delete_map`, `vacuum_restore_map`,
  `vacuum_merge_segments`, `vacuum_set_restricted_zone`, `vacuum_set_property`,
  `vacuum.send_command`…) when a user calls them, directly or through a script
  they run; automations still can, and everyday actions (cleaning,
  rooms, go to a point) stay open to everyone; refused right away when the robot is offline; one at a
  time per robot (double click, two tabs). If the map changes while editing (another floor), the edit
  is dropped instead of being written to the wrong map. Before a merge, split or
  restore, the robot backs up its map when the model supports it (not the D10
  Plus); without a real confirmation of that backup, you choose whether to go
  on. Deleting a map or mapping again cannot be undone (the recovery versions of
  that map go with it): a confirmation says so, and these actions are refused
  while cleaning, like merging, splitting or renaming a room and switching
  maps. Carpets, thresholds, furniture and curtains also go through the server
  (one change at a time, floor checked, robot backup first when the model
  supports it), but the robot does not acknowledge them; hidden rooms, floor
  type and carpet settings too (one change at a time, floor and connection
  checked). The new map choice after mapping also goes through the server,
  where the robot's answer is checked. Zones and renames are only reported
  "saved" once the robot acknowledges them; otherwise the interface says they
  were sent but not yet confirmed. Restoring a version of another floor selects
  that floor to back it up: if the restore does not go through, the previous
  floor is selected again, unless a cleaning has started meanwhile. A recovery
  version is restored by its file: if that version no longer exists, the
  restore is refused. The result shown is the robot's own: it may accept the
  request, then fail.
- **Voice commands**: only rooms of the selected map are recognised, by name
  (up to 3 per sentence); a sentence without a known room ("clean the dishes")
  is left to other intents. "Start /
  stop the vacuum" and "send the vacuum home" only work when the robot is the only
  vacuum exposed to Assist. An automation of yours with the same sentence runs too.
- **Backup file**: import lists the schedules before confirming, updates
  without duplicates, brings the zone versions back into the history and
  refuses zones from another robot or another map. From another robot, only
  full-clean schedules are taken over (room numbers and zones make no sense
  elsewhere).
- **Switching from Dreame Vacuum**: only the schedules created by Dreame
  Control are rewritten (`dreame_vacuum.*` → `dreame_control.*`,
  `dreame_vacuum_*` events → `dreame_control_*`, renamed IDs). Your other
  automations are never changed: they are listed with the changes to make.
  Those that refer to the device or to an entity by its internal id (device
  triggers and actions) are flagged too. If updating the schedules is
  interrupted (tab closed), it can be run again from the same browser.
- **Several floors**: a room or zone schedule only runs when its map is
  selected on the robot; its rooms can only be changed from that floor.
- **Schedule times**: in the Home Assistant time zone (shown in Schedules when
  it differs from the device's). An "advanced" automation (changed in HA
  outside the Schedules template) is never rewritten by Dreame Control and asks
  for confirmation before running.
- **Background image and named cleaning zones**: saved per floor
  in Home Assistant (the image among its uploaded images); the robot does not
  know about them. Deleting a map from Dreame Control deletes them too.
  Administrators only, like the other map changes.
- **On phones**: one finger scrolls the page, two fingers pan and zoom the map;
  zones, furniture and other shapes move with one finger.
- **Wall tablet**: the map pauses when the tab has been hidden for 30 s and
  resumes as soon as it comes back.
- **After an update**: an already open page offers to reload. If a tab cannot
  be loaded (connection lost, or old files replaced by the update), it says so
  and also offers to reload.
- **Reduced motion**: when your system asks for it (accessibility setting), the
  interface's animations are turned off.
