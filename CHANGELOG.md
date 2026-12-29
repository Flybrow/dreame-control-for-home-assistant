# Changelog

## 1.7.3 — 2026-12-29

Follow-up to the review of the integration for HACS, then to a new full audit. Every defect was reproduced before being fixed, and now has its test.

- **Before you update**:
  - **Command refused by the robot, or left unanswered**: the Home Assistant action fails and says so, whether it is a setting, a button, a cleaning or a map change. Most of them passed for successes. An automation or a script of yours therefore stops at that step, as with any Home Assistant action; with `continue_on_error: true`, it goes on (Dreame Control's schedules already do so for the settings).
  - **Assist**: the sentences now only control robots exposed to Assist (*Settings → Voice assistants → Expose*; vacuums are exposed by default). "Start the vacuum", "Stop the vacuum" and "Send the vacuum home" work when the robot is the only vacuum exposed, whatever the brand.
  - **Name of the vacuum**: that of its device, only once ("Robot", no longer "Robot  Robot"). Home Assistant's voice commands now find it under that name. If you had given an area to this entity rather than to its device, Home Assistant reports it in *Settings → System → Repairs* and tells you what to do.
  - **Map cameras**: their state is that of any camera, no longer the time of the map, which added a line to the history every few seconds during a cleaning. That time is still in the `updated_at` attribute.
  - **`vacuum_set_obstacle_ignore` action** (ignore an obstacle): reserved for administrators when a user calls it, like the other map changes. Automations can still use it.
  - **`vacuum_set_low_lying_area` action** removed: the robot always refused it.
- **More responsive Home Assistant**: time zones, map icons, the list of models and Assist sentences are prepared in the background, instead of briefly blocking Home Assistant at startup or whenever a floor is added. Room settings no longer copy the whole map on every message from the robot.
- **Connection**:
  - An automation that updates the entities (`homeassistant.update_entity`) while the robot is out of Wi-Fi range no longer leaves it in error until the integration is reloaded.
  - Account refused (password changed…): a robot controlled locally stays usable even after a Home Assistant restart. If it was off at that moment, sign in to the account again, or reload the integration once the robot is on.
  - Account unreachable at startup, or map of a floor that cannot be downloaded: the entities of the floors and rooms no longer disappear, and what is missing is requested again at the next updates, then every ten minutes.
  - Reloading, removing the robot or stopping Home Assistant: the robot is left right away. If Dreame's server did not answer, the wait could last 40 seconds. A failed load no longer leaves a connection open.
  - Dreame, Mova and Trouver accounts: the server address is asked to your network's DNS, no longer to an outside service.
  - Adding a robot with its address and token: an incomplete token is reported as such, and an unexpected error is no longer presented as an unreachable robot.
- **Live map of recent robots**: it no longer loses the rest of an update (path, cleaned floor) when an obstacle is detected or a room could not be cleaned, and is read in full when the robot suggests thresholds or goes through waypoints. An obstacle or a low-lying area removed by the robot disappears at once.
- **Privacy**:
  - The floor plan and Wi-Fi details are no longer recorded in Home Assistant's history.
  - The debug log and the diagnostics file, often attached to a public report, no longer contain the floor plan, the names of rooms, floors and zones, the Wi-Fi, the city, or the account identifiers hidden in file names. The map is only described there in figures.
  - Links to the map images change every 5 minutes, as for any camera (every hour before).
  - Downloaded map backup: the file is named after its floor and date, no longer after the identifiers of the account and robot.
- **Entities and actions**:
  - Vacuum: suction level and status translated in the Home Assistant dialog ("turbo" and "sleeping" were shown raw in every language).
  - Shortcut: when the robot refused its new name, no entity was updated any more afterwards.
  - Map restore, self-repair of the base or drying that the robot did not start: they are no longer shown in progress. After a restore left unanswered, the next one was refused.
  - Robot controlled locally (Xiaomi Home app) that does not answer: the action says so, instead of an "unknown error".
  - Actions that take one value per room (`vacuum_set_segment_type`, `vacuum_set_floor_material`, `vacuum_set_mop_type`, `vacuum_set_walls`): a room number written without quotes is understood. A malformed value has the whole action refused, instead of being ignored or applied in part.
  - `vacuum.clean_area` with rooms of another floor: the action says so, instead of succeeding without the robot moving. While the map of a floor is missing, it is refused and says so, rather than possibly cleaning the rooms of another one.
  - "Rooms have changed" repair: no longer raised by mistake at startup, and removed when the rooms are the same again (from Home Assistant 2027.1).
  - Vacuums excluded from the target of an action (Home Assistant 2026.11): the cleaning of a named zone and the Agenda take it into account.
  - Robot off when Home Assistant starts: the actions of the integration are known all the same. An automation running at that moment was reported as having an unknown action, to be removed.
  - `vacuum_call_action` and `vacuum_set_property` only accept commands of the robot. Any internal function could be called by its name, even the one that cuts the connection. Their error messages give the name that was asked, no longer an internal number.
  - About twenty actions had neither name nor description in the automation editor: they do now, in 6 languages. Dirty water channel reset: the proposed option was refused.
  - Next cleaning: an automation with no day ticked is no longer announced, Home Assistant never starts it.
  - Dates of the cleanings and of the map backups: in the time zone set in Home Assistant, no longer in that of the system (UTC in a container where it is not set). Those of the first and last cleaning are no longer one hour off when the clocks have changed since (summer, winter).
  - Several robots: the limits of a setting (area before self-clean…) are those of each robot, and follow its changes.
  - Map camera dialog: no more error when it opens. Volume: the icon is right from startup (it showed "muted").
  - Robot removed: its notifications go with it.
- **Interface**:
  - Map change refused by the robot: it is said to be refused, instead of "sent, not confirmed yet".
  - The next cleaning shown in the Agenda is the one of the "Next cleaning" sensor, for every user.
  - Non-administrators: the Map & zones tab, empty for them, is no longer shown.
  - Switching from Dreame Vacuum: an automation of yours containing a step copied from a Dreame Control schedule is no longer taken for one of its own. When interrupted (window closed, Home Assistant restarted), it resumes without forgetting what is left to fix; once finished, it is no longer offered. Voice aliases you had removed no longer come back. Automations that cannot be read right now (Home Assistant starting, connection lost): the card says so, and still offers to fix them.
  - Backup to a file: refused if an automation of the robot cannot be read, instead of being incomplete without saying so. Import: additions made to a schedule in Home Assistant in the meantime are kept. Robot schedules: never rewritten from an old copy when the robot does not answer.
  - Restoring a version of the zones: a tilted zone comes back straight, enlarged to the rectangle around it, and a message says so first. It came back lying flat, next to what it protected; this is still the case of versions kept before this update.
  - Consumable to replace: the alert is no longer lost when no phone is chosen yet. A threshold changed in the Settings applies to the whole page at once.
  - Connection to Home Assistant lost during an action: the error is stated clearly, instead of a code.
  - "Update available" notice: it can be closed.
- **Code**: the last remains of Dreame Vacuum's paid card and the unused code are gone; the map clean-up program and the table of the models, which the original driver keeps encoded, are shipped in clear. Log messages in English, like those of Home Assistant; they include the errors the original driver kept quiet about. Libraries: minimum versions stated. Licences of the map fonts added to the notices.

## 1.7.2 — 2026-12-27

- **README redesigned**: shorter texts, one icon per feature (in the style of the header), installation in three steps (a direct link opens each of the first two in Home Assistant), brands and models at a glance. The details (already using Dreame Vacuum, what is tested, limitations, uninstalling, screenshots) unfold on demand.
- **Installing from the Marketplace** is now explained in the documentation: since Home Assistant 2026.11, it replaces HACS and there is nothing to install first.

## 1.7.1 — 2026-12-27

- **Time fields and drop-down lists** (Schedules, Settings): light or dark like the theme on screen, no longer like the computer's own setting. When the two differed, the clock icon was black on black, or white on white.
- **Map with a custom theme**: its colours now also follow a dark theme that declares no dark variant, or a theme set on a single dashboard view. Rooms stayed light on a dark background (path almost invisible), or dark on a light one (outer walls almost invisible).
- **Live demo**: the Settings and Care tabs are complete (an error message replaced part of Settings; the consumables and the activity chart were missing in Care).
- **Documentation**: animated README header (instead of the GIF), up-to-date screenshots; README completed: supported robot series, local connection only for robots of the Xiaomi Home app, backup to a file, entities and actions, what is tested or not, limitations.

## 1.7.0 — 2026-12-26

- **Fix — duplicate "Cleaning finished" after "Stop" or "Return to base"**: on its way back, the robot still reports the task Home Assistant has just ended, and a reading requested right before the order could arrive after it. In both cases the cleaning seemed to start again (area and duration reset), then to finish a second time. There is now a single end, even if the return is paused, or the robot gets stuck on the way, and then resumed; a real start on the way back is still seen.
- **Robot driver: Dreame Vacuum 2.0.5** (was 2.0.3):
  - **Dreame, Mova and Trouver accounts**: start, area and map are updated live again (the integration now connects to the same server as the app).
  - **5 more models**, including MOVA P50 Pro Ultra and Aqua20 Pro Ultra Roller X.
  - **New settings** depending on the model, in the Settings tab: power-saving cleaning, active-light enhanced detection, stain recognition, obstacle crossing and clearance leg, minimal voice prompts, no wake word, lower hatch.
  - **Default room names** with a single capital letter in several languages (French, Spanish, Italian…): "Salle à manger" instead of "Salle À Manger". An automation or template comparing the old text needs updating; names you have chosen do not change.
  - **Water stains**: `water_stain_cleaning` option of the `vacuum_clean_segment`, `vacuum_clean_zone` and `vacuum_clean_spot` actions (models that support it).
- **Dreame, Mova and Trouver accounts, on top of this driver**:
  - Server address: the driver asks a public DNS service for it, like the app. A local address given by your own DNS (local cloud, Pi-hole, AdGuard) now takes precedence, and if the address obtained stops answering, the one from your DNS takes over. The server certificate is always checked.
  - Robot at rest: its state is read from the cloud once a minute, instead of every 10 seconds.
  - Map backup: no more wrong "not confirmed" when the robot does not send its live messages (its state is read every 3 seconds during the backup).
- **Full code audit** (bugs, silent errors, security, performance, memory). Every defect was reproduced before being fixed, and now has its test. In detail:
- **Current cleaning**:
  - Recharge in the middle of a cleaning: "Stop" is no longer greyed out, the main button says "Resume", and picking rooms or zones asks for a confirmation before replacing the task.
  - Finished rooms and progress: tracked by Home Assistant even with no page open, and kept while the robot recharges or washes its mops. The rooms of the previous cleaning no longer stay ticked when the next one starts.
  - Number of passes kept after a short connection loss.
  - After "Resume", the screen no longer goes back to "paused" for a few seconds.
  - "Go here": the map shows the destination, and the progress no longer shows the percentage and rooms of a whole-home cleaning.
  - Mapping: shown as such instead of "docked", with the "Dock" button to send the robot home.
  - End of task announced (event and notification) also for a zone cleaning on robots without "Go to a point" (D10 Plus included), and after a Home Assistant restart in the middle of a cleaning.
  - Tile: battery level and charging bolt are back. Robot unavailable: "—" instead of a red 0 % battery.
- **Schedules**:
  - Schedule changed or deleted elsewhere (another screen, the Home Assistant editor) while it is open: never overwritten any more. Both changes are merged; if they touch the same thing, nothing is saved and a message says so.
  - Schedule that turns off CleanGenius or the per-room settings before choosing the suction, mode or water level: it always starts and applies those settings (the cleaning could fail to start).
  - "Wait until home is empty": the floor, "Skip if already cleaned today" and the conditions are checked again when the robot is about to start.
  - "Skip if already cleaned today": a cancelled start (0 min, 0 m²) no longer counts as a cleaning.
  - These three points apply to existing schedules the next time they are saved. A condition changed later in the Home Assistant editor also needs the schedule to be saved again here: the list says so ("save again").
  - Setting that cannot be changed at the moment: its real choices stay available and the saved value is kept (the editor offered "unavailable", and restoring a backup cleared the suction level).
  - Schedule edited in the Home Assistant editor: a step disabled there is no longer shown as active; a condition enabled again, or Home Assistant not answering for a moment, no longer turn it into a "Custom" one.
  - Schedule opened while the previous one is still being saved, or whose floor is displayed afterwards: it keeps your changes, its rooms and its zones.
  - "Next cleaning": includes the robot's own schedules, the `vacuum.clean_area` action and repeats; no longer picks the wrong robot, floor (robot unreachable) or time window. The Agenda does the same; with two robots, it no longer announces an automation that starts the other one.
  - Times given by an entity (`input_datetime`…) and waits in seconds: described correctly in the list.
- **Map and editor**:
  - Pinching to zoom with a finger on a zone or a piece of furniture zooms the map instead of moving the shape.
  - Zone added while a save is in progress, or created elsewhere (Dreame app, another screen) while you are editing: kept. If the same shape changed on both sides, nothing is sent and a message says so.
  - Shape changed or cancelled right after a save, before the map is up to date: the editor starts from what has just been sent. An old map received late no longer brings back or removes a shape, and a threshold added then deleted no longer comes back.
  - Carpet moved or deleted while it is being sent: the change is applied to the carpet created by the robot.
  - Floor change refused by the robot: the interface stays on its floor (zones saved afterwards went to the wrong one). New map the robot refuses to keep or discard: the choice stays available.
  - Named zones of a deleted or replaced map: shown in the editor, where they can be deleted (their name stayed taken).
  - "No-mop" tool also offered for robots with a washing station or a built-in water tank.
  - Past cleaning, recovery version or Wi-Fi map opened during a cleaning: their rooms are no longer marked as finished or in progress.
  - Robot with no map: the interface says so instead of staying on "Loading map…".
  - Fast or full mapping: no longer offered during another mapping, nor during a recharge in the middle of a cleaning (it was refused there).
- **Backup and restore**:
  - The file also contains the schedules completed in the Home Assistant editor, and the import says what was only restored in part (condition, presence rule, setting).
  - Export before the map has arrived: the message says that its zones and walls are not in the file.
  - Map restore accepted, then failed by the robot: the failure is now reported.
  - Map restore that fails just as a cleaning starts: the floor is no longer changed in the middle of the task.
  - Version restored without having been displayed first: the map is up to date at once.
- **Voice and named zones**:
  - Robot offline: Assist and the named zones say so instead of answering "Starting".
  - Assist knows the rooms by the name you see (in your language), as soon as Home Assistant has started, and the zones whose name contains "zone".
  - Unnamed rooms, and rooms of the other floors: named in your language instead of English.
  - Robot's floor unknown: a named zone of another floor is no longer started.
- **Notifications**:
  - "Resume" on the notification of an error solved since then no longer starts a full cleaning.
  - Sensors, wheel, washboard…: "to clean" instead of "to replace".
  - Alert or phone changed on another screen: no longer set back to its old value by a page left open.
  - Connection lost during a change: the switch goes back to its real value and the error is shown.
- **Xiaomi accounts**:
  - Short outage of the Xiaomi servers: the map resumes by itself (it stayed frozen until the integration was reloaded), and the outage is no longer mistaken for a wrong password.
  - Session expired while the device list does not answer: the robot's address is kept (it became unavailable until a reload).
  - Account refused along the way (password changed, verification requested again): Home Assistant asks you to sign in again instead of leaving the map frozen without a word. A robot controlled locally stays usable meanwhile.
  - Pending request to sign in again: no longer cancelled by "Add integration".
  - Robot already set up, added again at another address: the integration is reloaded only once (Home Assistant announced it would stop accepting the previous way from 2026.12).
- **Security**:
  - Backup import: a schedule whose text contains a Home Assistant template (`{{ … }}`, `{% … %}`) is refused (it would have been run at every start), and only settings the robot knows are applied.
  - Dreame, Mova and Trouver accounts: time and size limits when an encrypted connection is opened (a faulty server could block the integration).
  - Download address of a map, and content of an unreadable map: never written to the log any more.
  - `vacuum_set_segment_type` action (type of a room) reserved to administrators, like the other map changes.
- **Other fixes**:
  - Two robots: the one that starts later is picked up by itself, and the page no longer switches to the other one.
  - New version notice: also shown on a page opened before the update on which nothing from Dreame Control had been displayed yet; over HTTPS, it no longer comes back by mistake after reloading.
  - History and Agenda: on a page left open, the cleaning that just finished comes first (it was placed last). A cancelled start followed by a real one within the same minute now gives two entries.
  - Times on a 12 or 24-hour clock, as in your Home Assistant profile.
  - History: a recharge or a mop washing in the middle of a cleaning is no longer taken for its end (pauses, errors and the person who stopped it are right). The interruption reason given by the robot is translated, and no longer shown for a completed cleaning.
  - Drop-down lists of the settings and carpets: always show the real value, even after a choice made here and then changed elsewhere.
  - Robot offline: Care, Agenda and History say so instead of "all good" and "no cleaning".
  - Robot maps: "Active map" follows a floor change made elsewhere.
  - Remote control: a second finger, or the mouse while driving with the keyboard, no longer changes the direction, and lifting that finger no longer stops the robot.
  - Dashboard already created at the address `dreame-control`: the integration starts anyway, without its sidebar page (the log says why).
  - Switch from a Dreame Vacuum already disabled: the entities you were using are enabled.
  - `vacuum_delete_map` action: the map number is required (without it, the action failed with a meaningless error).
- **Performance and memory**:
  - Schedules: in a large setup, up to 30 ms less work on every Home Assistant state change, and an editor that opens 3 to 5 times faster. History: about 1.5 ms instead of 10 on every change.
  - End of a cleaning: the maps of the history are no longer all copied (up to 2 s of work).
  - "Next cleaning": no longer recomputed every time an automation is triggered. Map picture of a disconnected robot: drawn only when a screen asks for it (and no more error 500 for its map data).
  - Integration reloaded during a reconnection (Dreame accounts), or page left while loading: no connection or listener left behind any more.

## 1.6.7 — 2026-12-22

- Home Assistant notifications: no more duplicate "Cleanup completed" notification when the robot reports charging and the end of the task in the same reading. In that case, the `dreame_control_task_status` end event is no longer sent twice either.

## 1.6.6 — 2026-12-15

- **HACS review requests**:
  - **Password and token masked** in setup and reauthentication, and never prefilled (the stored password is no longer sent back to the browser).
  - **Schedules tab reserved to administrators**, like automation configuration in Home Assistant. Other household members see the next run in the Agenda, thanks to the new **"Next cleaning"** sensor (HA and robot schedules, with the schedule name), also usable in dashboards and automations.
  - **Switch from Dreame Vacuum**: only the schedules created by Dreame Control are updated. Your other automations are never changed any more: they are listed with the exact changes to make ("old → new") and a link to open them in Home Assistant.
  - **Dreame / Mova accounts**: the MQTT connection now checks that the server certificate carries the server's name (or is one of Dreame's servers), not only that it is signed by Dreame's authority.
  - **Maps compressed off Home Assistant's event loop** (a map with its resources can exceed 1 MB).
- **Checks of the same kind**:
  - Unauthenticated icon resources view (for the Dreame Vacuum Card, not taken over) removed.
  - Map responses marked "private": never kept by a shared cache (reverse proxy).
  - Signed map download URLs removed from the log (the part after "?" no longer appears).
  - Cloud protocol strings in plain text in the code (they were base64-compressed).
  - Timeout on the Xiaomi captcha image download.
  - Interface: a user not yet known to the interface is no longer treated as an administrator (no admin-only feature called); backup import: a schedule never replaces anything but Dreame Control's own.
  - Switch: after switching, the automations to change stay listed with their changes until "Ignore".
  - "Next cleaning" also right during the repeated hour when summer time ends.

## 1.6.5 — 2026-12-13

- **Fixes (audit)**:
  - Switching robots while both are cleaning: the previous robot's progress (percentage, ticked rooms) no longer stays shown for the other one.
  - Schedules: "Open in HA" from the editor asks to confirm when there are unsaved changes (they were silently lost).
  - Schedules: a schedule whose floor condition, time or cleaning action was disabled or changed in Home Assistant becomes "custom" instead of being rewritten on the next save (and the Agenda no longer announces a run that will not happen); likewise for a schedule whose time was replaced in HA by another trigger.
  - Agenda: a time skipped by the switch to summer time (02:30 on the last Sunday of March) is no longer announced that day, like Home Assistant.
  - Backup import: a schedule that differs only by its named zones or its presence entities is no longer skipped as a duplicate.
  - Tile: with several robots, the name shown, the button's name and the window title are always those of the robot shown.
  - Named cleaning zone buttons: no longer removed and recreated at every Home Assistant start.
  - Live map: no more useless robot animation when its heading crosses ±180°; room area without its walls (models that report them); a gesture on a shape while a new map arrives no longer marks the editor as changed.
  - Map of a past cleaning: a rendering error shows its real message instead of "Unknown error".
- **Home Assistant "Cleaning finished" notification** (bell): it now gives the end time, area and duration ("Finished at 15:43: 21 m² in 34 min."), to tell several cleanings apart in the list. The false end the robot sometimes reports when a cleaning starts (0 m², 0 min) no longer creates a notification, as on the phone. Home Assistant languages the interface is not translated into: "15:43 · 21 m² · 34 min".
- **Documentation**: FEATURES.md describes progress with several passes (and its limits, in Good to know), passes first in the cleaning settings, the robot following its path and the box around the Lovelace card's foldable sections; README: progress with several passes tested on the D10 Plus; CONTRIBUTING.md: how the online demo is published.

## 1.6.4 — 2026-12-13

- **Fix — progress with several passes**: the robot reports the distinct area cleaned and does its passes room by room, so the area stops growing during the extra passes of each room, and the progress stayed stuck (around 95 %, "1 m² left") during them. The integration now remembers the passes asked when the cleaning is started from Home Assistant (interface, schedules, automations, whatever the target) and the time spent without the area growing: the progress keeps moving (extra passes estimated from the speed of the first, at most 99 % before the end), with "Pass 2/3" for one room or "3 passes" for several. Started from the Dreame app or a robot schedule: "Extra pass in progress" once the area has not moved for 5 minutes.
- **Robot on the live map follows its real path**: between two positions sent by the robot (every 2 to 4 s), it moves along the points of its path instead of a straight line (turns and U-turns respected, facing the way it goes), and the path drawn follows it frame by frame. Still about one position behind the real robot, like the data it comes from.
- **Passes with the cleaning settings** (Control tab): the number of passes is now the first item of the "Cleaning settings" section; on the Lovelace card, the summary of the collapsed section shows it ("Passes 2× · Turbo · …").

## 1.6.3 — 2026-12-13

- **Lovelace card: collapsible sections easier to spot**: the collapsible sections (cleaning settings, Home Assistant and robot schedules, zone and map management) are shown in a tinted box, with the arrow in a round badge. The Dreame Control page is unchanged.
- **Repository renamed** to `Flybrow/dreame-control-for-home-assistant` (old links redirect; HACS custom repository: nothing to do, or re-add it with the new address). **Live demo** in the browser (fictitious home): https://flybrow.github.io/dreame-control-for-home-assistant/?lang=en. README: shorter, with an animated overview and the compatible models; tips moved to FEATURES.md (Good to know), development to CONTRIBUTING.md.

## 1.6.2 — 2026-12-12

- **Lovelace card: cleaning settings collapsed** (Control tab): the "Cleaning settings" section (suction, cleaning mode, water…) is collapsed by default, with a summary of the current values below its title; tap it to show the settings. The Dreame Control page is unchanged.
- **Fix — setting names**: after renaming the robot's device in Home Assistant, the settings showed its name in front of theirs ("Dreame D10 Plus Cleaning mode" instead of "Cleaning mode").

## 1.6.1 — 2026-12-12

- **Full cleaning in several passes** (Control tab): the number of passes is now offered for a full cleaning too. With 2 or 3 passes, all the rooms of the floor shown are cleaned, in their order (the robot does not repeat its own full cleaning; areas outside rooms are not cleaned).

## 1.6.0 — 2026-12-12

- **Map background image** (Map & zones › Background image): a plan of your home shown on the map, per floor, on all your screens. Drag its centre handle to place it, pull a corner to resize it; quarter turn, fine rotation, opacity, "Fit to map". Kept in Home Assistant: the robot does not see it.
- **Tap a piece of furniture or a rug in Zone mode**: the cleaning zone around it is created (tap again to remove it). Robot or Home Assistant furniture, drawn or detected rugs.
- **Named cleaning zones** (Map & zones › Cleaning zone, all robots): a name is asked when adding one, each zone can be renamed in the tool's list and its name shown on the map (eye, hidden by default). Kept in Home Assistant (the robot does not know them), they are started by tapping them in Zone mode, from their **button** "Clean `<name>`" (one entity per zone), a **schedule** ("Named zones"), **Assist** ("Clean the sofa zone") or the `dreame_control.vacuum_clean_named_zone` action. Furniture already kept in Home Assistant becomes named zones after its type. The **Furniture** tool (furniture type, saved in the robot) is still offered to robots that handle it.
- **Schedules: more options**: number of passes for a full cleaning too (all the rooms of the floor), and **robot settings** applied just before cleaning, depending on the model (cleaning mode, water, CleanGenius, route, carpet boost, customised per-room settings, cleaning sequence, mop…).
- **Zone: list of furniture and rugs** below "Add zone", to tick to create their zone, besides tapping the map.
- **Schedules: more triggers and conditions** for Home Assistant schedules. Triggers: other times, when everyone leaves, when an entity changes state (the set time becomes optional). Conditions: entity state, numeric value, time range, workday, calendar free. Custom automations show their triggers and conditions in plain words.
- **Robot schedules** in the Schedules tab, below the Home Assistant ones: those stored in the robot, as in the Dreame app (they run even when Home Assistant is off). Time, every week or once, full cleaning or rooms picked on the map, suction and water; turn on / off, create, edit, delete. Only the edited schedule changes, the others are sent back as they are.
- **Fix — moving a shape with a finger**: on phones, a zone, a piece of furniture, a virtual wall… did not move when dragged (the browser took the gesture for a page scroll and cancelled it).

- **Map & zones in two sections**, collapsible, one open at a time, with a short explanation: "Zone management" (open on arrival, on no-go zones) and "Map management" (rooms, maps, background image).
- **Schedules tab redesigned**: two collapsible sections, collapsed when the tab opens, with the number of schedules in the title and a short description below (the comparison text at the top is gone). "More settings" saves the schedule then opens its editor in Home Assistant. A schedule to which triggers or conditions were added in HA stays editable in the Schedules tab: those additions are shown there and kept as they are. Sections open and close with an animation. Robot schedules: water is offered even when its setting is unavailable (tank removed).
- **Fix — audit**:
  - Map editor: a room merge or a carpet change retried "without backup" after the robot switched floors went to the other floor; it now stays on the floor it was made on.
  - A hidden room can be shown again: a "Hidden rooms" list in Map & zones › Rooms.
  - The Agenda's "Next cleaning" also counts the robot schedules, and the automations changed in Home Assistant (from their set time): it showed "None" for them.
  - "Go here" and "Clean around" ask before replacing the current cleaning, like the long-press menu; "Start" can no longer be sent twice by a double click.
  - Zone history: "Restore" asks for confirmation and only lists the versions of the floor shown.
  - Robot schedules: the list is read again from the robot before each change (except within 30 s of the previous one, which it already includes), so a schedule deleted in the Dreame app no longer comes back.
  - Map backup: a late-listed earlier backup can no longer be taken as proof of a new one.
  - The `dreame_control.*` actions that change the map or the robot deeply, and `vacuum.send_command`, are admin-only when a user calls them, directly or through a script they run (automations still can).
  - Smaller fixes: long-press menu closed on a floor change; with unsaved changes, the tile's window asks before closing and the browser asks before leaving the page; refused settings no longer leave errors in the console; room names of a past cleaning taken from its own map; map deletion also counts the robot schedules on its rooms; empty map or room names refused; a background image used by another robot is kept; a change interrupted by a reload of the integration sends nothing; Dreame Control setup errors no longer block the robot.

## 1.5.0 — 2026-12-08

- **Schedule presence explained and configurable**: the Schedules editor shows what "home empty" is based on (by default Home Assistant's Home zone, i.e. the people at home) and what detects a presence right now. You can base it on the entities of your choice: people, trackers, presence, occupancy or motion sensors (an unavailable entity counts as a presence). A condition changed in Home Assistant is still kept.
- **Device card** (Settings): model, firmware, Wi-Fi network and signal, IP address, time zone, voice language.
- **Station alerts** in the Care card: clean water tank empty or missing, dirty water tank full, dust bag to check, detergent low (models with a station).
- **History**: cleaning mode (customised, CleanGenius…) and the rooms the robot could not reach, with the reason (closed door, passage too low…), on models that report them.
- **Remote control**: also with the keyboard's W A S D (Z Q S D on AZERTY).
- **Per-room settings**: mop type, for models that change mops by themselves.
- **Fix — quick cleaning settings**: the mopping type never showed below the commands (wrong name); the CleanGenius mode is added. A test now checks that every setting read by the interface exists in the integration.

## 1.4.0 — 2026-12-08

- **Cleaning order**: in Map & zones › Rooms, "Set the order" lets you tap the rooms in the order you want, on the map or in the list; the numbers show on the map as you go. Rooms you skip follow in their current order. Sent through the same protected command as the other room settings (robot reachable, one change at a time, floor checked).
- **History easier to read**: cleanings grouped by day ("Today", "Yesterday", then the date), totals of the last 7 days (cleanings, time, area), and starts cancelled right away (0 min, 0 m²) folded behind a button.
- **Why a cleaning stopped**: each cleaning shows who started it and, when interrupted, who stopped it (person, script, automation, or the robot / outside Home Assistant), the pauses, the errors met (translated, with their explanation when the cleaning is open) and the reason given by the robot on models that report it. Read from the Home Assistant logbook (kept 10 days by default). When the robot reports its state late, without the origin, the action called just before on this robot is used (administrators only, as Home Assistant restricts it); otherwise the origin is left out rather than guessed.
- **Fix — "Cleaning finished" notifications**: when a cleaning started, phones could receive "Cleaning finished: 0 m² in 0 min" several times (the robot briefly reports its previous "task completed" state and the integration took it for the end of a task); and the real end was sometimes notified twice. Now one notification per cleaning, at its real end.
- **Clean-up**: removed the notification for schedules from the 0.9 beta and the "Save again" banner for schedules saved by 1.0.0, along with unused code. A room or zone schedule saved by 1.0.0 is no longer flagged: save it again once from Schedules.

## 1.3.0 — 2026-12-07

- **Lighter loading**: the file loaded on every HA page drops from 416 to 243 KB. Only the user's language is downloaded, and the Map & zones, Schedules, Settings and History tabs are loaded the first time they are opened. If one cannot be loaded (connection lost, or files replaced by an integration update), the interface says so and offers to reload the page.
- **Smoother loading**: a softly pulsing grey floor-plan outline replaces "Loading map…", and each tab fades in.
- **Native map**: cross-fade between the integration's image and Dreame Control's drawing, both ways.
- **Reduced motion**: when the system asks for it, continuous animations (robot ring, current room dot) are turned off, like the others.
- **Vibration**: a short haptic feedback accompanies a long press on the map, picking a room, the toggles (lock, 3D, native map) and the menu button. Home Assistant handles it (browser vibration or companion app), following the "Vibrate" setting of the profile.
- **Lovelace card**: the map's floating buttons (locate, lock, 3D, native map) fold into a menu button. One tap unfolds them in a cascade; another tap, a tap on the map or Escape folds them back. A dot on the menu button shows when a setting is on (lock, 3D or native map). The animation is skipped when the system asks for reduced motion. The panel header keeps its buttons.

## 1.2.1 — 2026-12-07

- **Native map**: the robot now moves smoothly instead of jumping from one position to the next, and its path follows it, as on Dreame Control's drawing. The image is drawn by the integration without the robot or path, with the same settings as the map camera (colours, icons, hidden objects). Dreame Control draws them on top, and the image is only sent again when it changes. Notifications and the map camera are unchanged.

## 1.2.0 — 2026-12-07

- **Native map**: new button on the map (panel and Lovelace card, choice remembered per robot and per device). It shows the image drawn by the integration, the same as in notifications, in the Dreame app style, instead of Dreame Control's drawing. Room selection, zones, labels and long press still work on top. The 3D view, previews (history, recovery) and zone editing keep Dreame Control's drawing.

## 1.1.0 — 2026-12-07

**Breaking change**: Home Assistant **2026.10** minimum (1.0.0 announced 2025.1, never tested); HACS will not offer this version to an older install.

- Latest fixes:
  - **Non-admin household member**: Schedules, Agenda and "Run now" (with its protection against rooms of another floor) read the schedules again, through a read-only command limited to this robot's automations (details only for plain Dreame Control schedules).
  - **Switching from Dreame Vacuum**: triggers on this robot's `dreame_vacuum_*` events rewritten to `dreame_control_*` (others, and unfiltered ones unless no other robot is known to stay under Dreame Vacuum, listed to be fixed by hand); entities you had enabled under Dreame Vacuum enabled again; "Show as" and categories kept; Dreame Vacuum's longer history used again by the statistics.
  - **Schedules**: a "dc:" action or condition duplicated in the HA editor makes the schedule "advanced" (no longer removed on the next save); default name with the robot's name; list no longer overwritten by an older answer.
  - **Map**: changes refused while the robot's map is not loaded (at HA startup, a restore could write the zones to another floor without a snapshot); floor checked again after the snapshot; walls attached to a room drawn as walls (3D relief); no more false "cannot draw the map" when only the selection layer is refused; profile primary colour and recent colour formats used; the map no longer slides under the long-press menu; confirmation before a long press replaces a running task; live map sent again after a failed render.
  - **Accessibility**: rooms selectable with the keyboard in Schedules and the Rooms tool; choice settings named for screen readers; larger obstacle targets.
  - **Assist**: "send the vacuum home" and "renvoie-le à la base" (with or without hyphen) recognised; only rooms of each robot's selected map are registered, read by map id (two maps with the same name no longer mix).
  - **Server**: `maps/action` refuses an unknown or zero map id. Non-admins only get the details of plain Dreame Control schedules (a schedule completed in HA, e.g. with a notification, shows as "custom").
  - **Tooling**: post-update check: a refused read (non-admin token) is reported instead of "no problem", Dreame Vacuum messages ignored; CI: the latest HA release is checked to be really installed, GitHub actions on Node 24, weekly dependency updates (Dependabot, to the dev branch); development tools updated (vitest 5, puppeteer 26: no known vulnerability left); screenshot server limited to the local machine.
- More fixes:
  - **Switching from Dreame Vacuum**: `dreame_vacuum.*` actions in this robot's automations are rewritten to `dreame_control.*` (they no longer controlled anything after the switch); "device" automations listed to be fixed by hand; fixing the automations can be run again if the tab was closed during the switch; explanation text corrected; the "Automations to fix" card can be dismissed (it only comes back for a newly affected automation).
  - **Non-admin user**: no more calls to an admin-only API (risk of repeated "login attempt failed" notifications, or even an IP ban).
  - **"Resume"**: no longer offered (error banner, main button) when no task is in progress, instead of starting a full clean.
  - **Map**: blank map on iPhone after growing detected and drawn smaller; reduced preview now shown; maps rotated by 90°/270° turn the same way as the camera image; phone layout on older Safari; colour fallback on iOS < 16.2 (whole interface); obstacle error shown in the right window; tile popup up to date after the switch; labels hidden during the 2D/3D transition; map card editors retry when HA does not answer.
  - **Server**: a failed restore of another floor selects the previous floor again; new zone snapshots strictly checked against the floor, versions without floor skipped on import; hidden rooms, floor type, carpets and the new map choice protected (lock, floor, connection); renames confirmed by the robot; stricter backup proof; renaming a room without changing its name no longer blocks the editor; Assist only recognises known rooms ("clean the dishes" is no longer caught) and a room name with a special character (`\`, `;`…) no longer breaks HA voice commands; room names with a hyphen or in other scripts (Thai, Devanagari…) recognised; two rooms with the same name are no longer guessed (neither is cleaned); renaming a room missing from the map is refused at once.
  - **Schedules**: "Run now" warns about waiting for an empty home; import no longer takes a different schedule for a duplicate; default name follows the time; YAML package automation read-only; deleting a map warns about its schedules.
  - **Tooling**: CI check with the latest Home Assistant release and weekly run; screenshots fail on a blank map or wrong tab; post-update check reads schedule traces; compatibility test applied to the published bundle; full Apache-2.0 text in the licences.
- Further fixes:
  - Carpets: saving a carpet keeps the ID (so the type, fringe and cleaning settings) and the oval shape of every carpet; zones are only sent again when they changed.
  - Switch from Dreame Vacuum: Dreame Control schedules targeting a renamed entity are listed then fixed; entities matched by platform.
  - Merge, split and map objects refused if the floor changes during the backup, and merge, split and carpets refused if cleaning starts during it; restore without robot answer reported clearly; renaming a map requires a name (in the interface).
  - Import: a reinstalled robot is recognised; another robot's automation is never overwritten; malformed file without crash.
  - Map: obstacle of a preview without wrong photo or "Ignore"; oversized preview reduced or given up cleanly; robot choice ignored when the selector is off; "go here" target shown; zoom kept on resize; focus returned when pop-ups close.
  - Detected carpets you had ignored stay ignored after saving. Robot identifier in backups specific to your Home Assistant installation (an older backup is recognised by its device entry or name).
  - 0.9 schedules removed with the device; third-party licence notices (Lit, MDI icons) in the package.
- Reliability of map changes and import:
  - Zones only reported "saved" with the robot's acknowledgement; carpets, thresholds, furniture and curtains go through the server (lock, floor, backup, refused while cleaning when carpets are involved); merge, split, room rename and map switch refused while cleaning; restore by the version's file (refused if that version no longer exists).
  - Import from another robot: full cleans only; old file from another robot recognised; duplicates avoided even when the ID disappeared; two schedules imported in the same millisecond no longer overwrite each other.
  - "Wait until the home is empty" no longer starts when presence is unknown (new or saved-again schedules; older ones are flagged in Schedules with a "Save again" button); seconds of a time set in HA kept; Save disabled without a valid time.
  - Switch: entities without an equivalent listed before confirming. 0.9 beta schedules (not migrated by 1.0.0) reported once at startup by a notification listing them in detail (time, days, rooms or zones, passes, suction, presence), so they can be recreated.
  - Map and gestures: see the map fixes (3D on a rotated map, obstacle photos, refused canvas on iPhone, accessibility of the pop-up and tabs).
  - Assist no longer reacts to "lave…" (French "wash"). Licences (project, upstream) included in the installed package.
  - Tooling: CI check that the generated upstream code matches the sync script; wider contract test; post-update check with certificate verification by default.
- **Important fixes**
  - Room or zone schedules: they compared the wrong map identifier (live map instead of the floor) and never ran. A schedule saved with the old identifier is flagged in Schedules, with a "Save again" button (nothing changes without your click).
  - Room merge and split: the wrong map identifier was sent to the robot (likely failure on a single floor).
  - Several floors: editing a schedule of another floor no longer moves it to the displayed floor; "Run" refuses a schedule of another floor; room names no longer mixed between floors; merge or split refused if the floor changed while editing.
  - Robot backup before a change: an old "success" is no longer taken for the new one, a brief success is no longer missed. The backup only counts as done on real proof (otherwise you choose to go on without it); restore always preceded by a backup whatever the floor; deletion, restore and mapping refused while cleaning; clearer deletion and mapping confirmations (cannot be undone, recovery versions lost).
  - Backup import: updates without overwriting changes made in HA, without duplicates, ignores a suction level the robot does not know.
  - History version of another floor: clear message. Changed wear threshold applied immediately. Long press on a preview map (recovery, history): no more action sent to the robot; on the Wi-Fi map only "The Wi-Fi router is here" is offered.
  - The "auto empty not performed (Do not disturb)" notification no longer comes back at every Home Assistant start.
- **Map**: angled zones shown with their angle (warning before saving, the robot only accepts straight zones); oval carpets; Wi-Fi map without fake rooms; pinch also pans; reliable two-finger gesture in cooperative mode; cooperative mode correct on a landscape iPad; map no longer stays blank if the iPhone refuses a canvas; animation resumes correctly when coming back to the page.
- **Interface**: unsaved changes also reported when closing the pop-up or switching robots; Schedules read-only for non-admins; readable error messages; sensor units respected; user wear threshold used everywhere (for an admin; default threshold otherwise); history without wrong "Interrupted"; rooms selectable with the keyboard (room list); accessibility (roles, labels, keyboard menu).
- **Server**: safer switch from Dreame Vacuum (resume kept after a partial failure, no double run, aliases and Assist exposure kept, only user-disabled entities stay disabled); sidebar panel removed when there is no device left; Assist: room names containing "and", sentences removed without a device; notifications separated by type; inactive leftovers of the paid card removed.
- **Translations**: setup wizard translated into German, Spanish, Italian and Dutch; German formal, Spanish interface informal; unused keys removed.
- **Quality**: Home Assistant 2026.10 minimum (tested version); interface tests (Vitest), interface ↔ server contract test, static analysis (ruff), tests on the minimum HA version in CI, full check script, read-only post-update check, English README screenshots.

## 1.0.0 — 2026-12-06

First stable release. Everything below was added or fixed since the 0.9.0 beta.

**Breaking change since 0.9.0**: beta schedules (internal scheduler, `dreame_control_schedule` event) are replaced by real Home Assistant automations; old ones are not migrated automatically, recreate them in Schedules.

Added between the beta and 1.0.0:

- After a mapping, a banner asks to keep the new map or go back to the previous one (the robot waits for this choice). The fast mapping confirmation now warns that the new map replaces the current one.
- Robot shown on its dock when docked and the map has no position (e.g. after restoring a map). Remote control: note that the robot does not report its position while driven by hand.
- Schedules are now real Home Assistant automations (category and label "Dreame Control"): visible in the automation list, every automation option, traces. The Planning tab lists every automation of the robot; simple editor with presence (skip / wait until home is empty) and "skip if already cleaned today"; custom automations open in the Home Assistant editor. The internal scheduler is removed.
- Switch assistant (Settings): replaces Dreame Vacuum and gives its entity IDs and customizations to Dreame Control, so automations and dashboards keep working.
- Lovelace card editor (robot, layout, tabs, height) with compact and map-only variants. Point mode (go here, clean around). Quick cleaning modes. Advanced rooms (room type, hide, floor type and board direction, cleaning order on the map). Activity chart (week / month). Export / import. Phone notifications (finished with map, errors with Resume / Dock buttons, worn consumables), worn parts added to a to-do list. Assist voice commands (FR / EN). Wi-Fi coverage map (supported models).
- Interface in German, Spanish, Italian and Dutch. Experimental furniture and curtain editing (supported models). Known limitations in the README.
- Lovelace card: tabs stay fixed while the tab content scrolls; automatic height (no height set) makes the card grow with its content; one finger scrolls the page, two fingers move / zoom the map (Ctrl + wheel on desktop); lock button; the locate button centres on the robot (tap again: whole map). New tile card (state and buttons) opening the full view in a pop-up.
- New app-style layout for the Dreame Control page and the tile pop-up: status header (robot with battery ring, state, next and last cleaning, maintenance alerts), large map, tab content in a bottom sheet (drag or tap the handle), bottom navigation bar; separate Home Assistant cards, full width. The Lovelace card keeps its layout.
- The Dreame Control page becomes a control console: page tabs at the top (Control, Map & zones, Planning, Settings, Care, History); on large screens a column of cards (status with battery / area / time, cleaning, cleaning settings, agenda, maintenance) next to a large map card with its own header; on phones one column, map first; Settings and Care as a grid of cards. Replaces the app-style layout.

1.0.0 fixes and additions:

- App features added (equipped models; not tested on the D10 Plus): type and cleaning of each carpet; wrongly detected obstacle can be ignored (or not); per-room mop settings (humidity, route, pressure, temperature); shortcuts renamed or deleted; new map by full mapping; router position on the Wi-Fi map; settings search.
- Further fixes:
  - Room or zone schedules tied to their map: on another floor they do not run (shown in the list). Cleaning selection and schedule draft cleared when the map changes.
  - Map paused when the tab has been hidden for 30 s (wall tablet, screen off): the robot is no longer polled for nothing; resumes on return.
  - History: a cleaning's map is found by its exact date (two cleanings in the same minute no longer shift the display).
  - Remote control: commands sent in order, stop always last; stops with a message on the first failure; arrow keys supported.
  - Backup import: the file's zone versions join the history (same robot).
  - Schedules: a wait timeout stored differently by HA (object, seconds, 1 h 30) is no longer overwritten on save.
- Actions (clean rooms, zones…): choosing the vacuum works again in the HA visual editor (it was looking for Dreame Vacuum entities).
- Fixes:
  - Editor and maps: admins only (a message replaces the tools otherwise); edit dropped if the map changes, zones sent with the expected map; backup before restore (supported models); confirmation before draining, emptying the tank, base self-repair and map backup; warning before leaving a tab with unsaved changes.
  - Map: hidden rooms neither drawn nor clickable, framing without them; mopping paths recognised as cleaning; selection drawn on its own layer and path cached (smoother gestures); the view no longer drifts when the map grows and resets on a floor change; 3D walls no longer cut at the edges; gesture fixes (double click, stylus, three fingers, interrupted shape drag, shape deleted on click).
  - Cleaning: "Resume" only when paused or in error, and really resumes in error; no percentage for spot cleaning or "go here".
  - Schedules: enabled state kept up to date, Agenda card refreshed after saving, faster loading; backup import checked (list shown before confirming, schedules rebuilt for the robot, zones from another robot or map refused).
  - Assist: rooms of the selected map only; clear answers (no robot, several vacuums, failure).
  - Notifications: no alert for an error already present at startup or after being unavailable.
  - Misc: switching from Dreame Vacuum can resume if HA stops halfway; robots not loaded yet are left out, map reloaded after a device reload; "Loading" instead of "No device"; dates in the HA profile time zone; duration units respected; popup released on close, iPhone notch aware, Escape ignored under an HA dialog; accessibility (keyboard on the tile, roles, labels).
- Safer map changes: clear refusal when the robot is offline, one change at a time (double click, two tabs), a command refused by the robot is reported instead of shown as successful, backup before merge / split awaited until it really succeeds.
- Live cleaning progress: progress bar and remaining area (status card), finished rooms ticked, current room highlighted on the map, rooms outside the task dimmed.
- Long press (or right click) on the map: clean this room, add it to the selection, open its settings, go to this point, clean around it.
- Clearer 3D map (furniture legs as subtle dots, soft shadow at the foot of walls, floor thickness); robot selector in the full card and in the tile.
- Map: soft pastel colours (light and dark themes), smoothed path that gets stronger towards the end, cleaned area shown in a lighter tone.
- 3D view (2D / 3D button, remembered per robot): perspective map, raised walls, room names always upright; gestures and editing also work in 3D.
- Control buttons follow the robot state (tile, Lovelace card, page): Stop greyed out with no task running, Dock hidden at the station and greyed out while returning, Pause while returning, everything greyed out when the robot is unavailable. Tile: current room and area while cleaning, ⚡ while charging, no double press.
- Audit: many fixes (switching robots, map reconnection after an HA restart, cleaning-finished notifications, backup before merge / split, schedules edited in HA kept, time zone, memory).

## 0.9.0 (beta) — 2026-12-06

First public beta.

- First beta: standalone integration (Tasshack v2.0.3 backend, without the paid
  card), import from Dreame Vacuum, sidebar panel and Lovelace card with live
  map, full / room cleaning and basic controls.
- Zone cleaning like the app: add up to 5 zones, move and resize them on the map, 1 to 3 passes (also for rooms). Controls in a side column on wide screens.
- Smooth robot movement: interpolated between positions at the measured update rate, path follows the robot.
- Map editor: no-go zones, no-mop zones, virtual walls (add, move, resize, delete, save); every save keeps the previous version in Home Assistant, restorable from the history.
- Rooms: rename, split (dashed line), merge two rooms; map backup by the robot first when supported.
- Schedules run by Home Assistant: time, days or once, full / rooms / zones, passes, suction, "only when nobody is home"; run now, enable / disable. Event `dreame_control_schedule` after each run (removed in 1.0.0).
- Interface in tabs: Clean, Map, Schedules. Bundle served with no-cache (updates without clearing the browser cache).
- Automated tests (config flow, schedules, history) in CI.
- Settings tab (grouped, adapts to each model), Care tab (consumables with wear bars and reset, statistics), History tab (each cleaning with its map and path shown on the main map).
- Per-room settings (custom suction / passes per room, cleaning order) and floor selection for multi-floor maps, in Map → Rooms.
- Map management (recovery versions with preview and restore, rename, delete, select, fast mapping), remote control, shortcuts, carpets / thresholds / furniture / AI obstacles with photo (supported models). Smooth map rendering (rounded outlines, clean diagonals), redrawn only when the map really changes.
- Errors and warnings: banner on the map with the translated explanation, the illustration of the fix and actions (resume, dock, clear warning). Integration icon (brand).
