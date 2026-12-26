[![Dreame Control for Home Assistant: live map in 2D or 3D, map editor, schedules, settings, care and history (opens the live demo)](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/header.svg)](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=en)

# Dreame Control for Home Assistant

[![English](https://img.shields.io/badge/lang-English-blue)](README.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-lightgrey)](README.fr.md) [![Live demo](https://img.shields.io/badge/demo-try%20it%20online-03a9f4)](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=en) [![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5)](https://hacs.xyz/) [![Release](https://img.shields.io/github/v/release/Flybrow/dreame-control-for-home-assistant)](https://github.com/Flybrow/dreame-control-for-home-assistant/releases)

A free, all-in-one Home Assistant integration for Dreame robot vacuums (also
MOVA, TROUVER and some Xiaomi models), with a complete visual interface and
Lovelace map card: live map, room / zone cleaning, map editor, schedules,
settings, care and history — the essentials of the mobile app, in your Home
Assistant theme.

**[Try the live demo](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=en)** in
your browser (fictitious home, nothing to install).

> **Version 1.7.0** ([what's new](CHANGELOG.md)). Used daily on a DreameBot D10
> Plus; features specific to other models (camera, mop washing, carpet
> recognition…) are not yet confirmed everywhere (see [Tested](#tested)).
> Feedback welcome in the
> [issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Features

- **Live map** in 2D or 3D, the robot moving smoothly along its path; long
  press a room to clean it or open its settings.
- **Cleaning** of the whole home, of rooms (in the order you tap them), zones or
  a point, with passes and cleaning settings; progress room by room and
  current pass; remote control.
- **Map editor**: no-go and no-mop zones, virtual walls (last 30 versions can be
  restored), carpets, thresholds; rooms (rename, split, merge, order, per-room
  settings), floors, recovery maps, background plan, named cleaning zones.
- **Schedules**: Home Assistant automations (presence, more triggers and
  conditions) or the robot's own schedules, as in the Dreame app.
- **Settings** grouped by theme with search, **care** (consumable wear,
  statistics), **history** with who started each cleaning, its map and its
  path.
- **Errors** explained with their solution, phone notifications, **Assist**
  voice commands ("clean the kitchen").
- **Sidebar panel**, **Lovelace card** and **tile**, in your theme, for phone,
  wall tablet and PC; several robots; 6 languages.
- **Entities, actions and events** for your automations and dashboards,
  including the "Next cleaning" sensor and the `vacuum.clean_area` action (by
  Home Assistant area).
- **Depending on the model**: station (emptying, mop washing and drying, tank
  alerts), obstacle photos, Wi-Fi map, Dreame app shortcuts.
- **Backup** to a file: no-go and no-mop zones, walls, Home Assistant schedules.
- **Standalone** (robot driver included), and a **switch from Dreame Vacuum**
  that keeps your entity IDs, updates Dreame Control's schedules and lists the
  changes to make in your automations.

Everything, tab by tab, with tips and the details of each safeguard:
[FEATURES.md](FEATURES.md).

| Map editor | Schedules | Phone |
|---|---|---|
| ![Editor](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/editor-dark.png) | ![Schedules](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/planning-light.png) | ![Phone](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/phone-light.png) |

| 3D view | Settings (with search) | Dashboard tile |
|---|---|---|
| ![3D view](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/3d-dark.png) | ![Settings](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/settings-dark.png) | ![Tile](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/en/tile-light.png) |

*Screenshots show a fictional home (demo mode).*

## Compatible models

The robots supported by the driver of
[Dreame Vacuum](https://github.com/Tasshack/dreame-vacuum), on a Dreamehome,
Xiaomi Home, MOVAhome or TROUVER account: Dreame Aqua, C, D, F, GoVac, L, M,
Master, Matrix, P, S, W, X and Z series (D10 Plus, L10s Ultra, L40 Ultra,
X40 Ultra, X50 Ultra, Matrix10 Ultra, Aqua10 Ultra Roller…), MOVA and TROUVER
robots, and some Xiaomi ones (Mi Robot Vacuum-Mop, X10+, X20+, S10+, M40,
Omni…) — [full list with model codes, and unsupported models](https://dreame-vacuum.tasshack.com/guide/more/supported-devices).
Tested daily on a **DreameBot D10 Plus**: the interface adapts to what each
model reports; please report any problem with yours in the
[issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Installation

1. HACS → search for **Dreame Control**. If it is not listed yet (inclusion in
   the default catalogue pending): *Custom repositories* → add
   `https://github.com/Flybrow/dreame-control-for-home-assistant`, type *Integration*.
2. Download **Dreame Control**, restart Home Assistant (2026.10 or newer).
3. *Settings → Devices & services → Add integration → Dreame Control*.
   - If **Dreame Vacuum** is installed, choose *Import from Dreame Vacuum*:
     same device and credentials, nothing to type.
   - Otherwise, sign in with a Dreamehome, Xiaomi Home, MOVAhome or TROUVER
     account, or use a local connection (robots of the Xiaomi Home app only: IP
     address and token; without an account the map is not available).
4. Open **Dreame Control** in the sidebar, or add the
   `custom:dreame-control-card` card or the `custom:dreame-control-tile-card`
   tile to a dashboard.

Dreame Control has its own domain (`dreame_control`): it can run next to
*Dreame Vacuum* while you try it. **Going back**: as long as you have not run
the switch, removing Dreame Control is enough, Dreame Vacuum is untouched.
**The switch itself is final**: it removes the Dreame Vacuum entry to take over
its entity IDs; going back to Dreame Vacuum then means setting it up again.
Schedules created by Dreame Control are automations (category and label "Dreame
Control"): remove them too if you uninstall, and the category and label if you
no longer need them.

## Tested

| Feature | Status |
|---|---|
| Live map, room / zone cleaning, settings, care, history, schedules, editor (zones, walls), errors, notifications, remote control, new map choice after mapping, recovery map restore, progress with several passes | Tested (DreameBot D10 Plus) |
| Room split / merge, multi-floor, several robots, cleaning at a point, background image, named cleaning zones (button, action, Assist, Schedules), zone created by tapping furniture | To be confirmed |
| Signing in with a Dreamehome, MOVAhome or TROUVER account, local connection | To be confirmed (tested with a Xiaomi Home account) |
| Washing station (mop washing and drying, tanks), carpets (type and cleaning per carpet), thresholds, furniture, obstacle photos and ignored obstacles, shortcuts (run, rename, delete), per-room mop settings, router position on the Wi-Fi map, full mapping | Models with these features only, to be confirmed |

## Known limitations

- **Live video** (camera models) is not available: Dreame streams it through a proprietary, encrypted channel reserved for its app.
- **Robot position while driving by hand**: the robot does not report it, neither during remote control nor once stopped. The map updates again at the next cleaning or mapping.
- **Low-lying areas** are only shown on the native map, and cannot be edited (not supported by the robot driver).
- **Angled zones** (drawn at an angle in the Dreame app, recent models): shown with their angle, but straightened if you save zones from Dreame Control (the robot driver can only write straight zones; a warning says so before saving).
- **Editing the robot's furniture and curtains** (models that handle them) is experimental: not yet tested on a real robot (you are asked to confirm before sending). Named cleaning zones are not affected: nothing is sent to the robot.
- **Voice commands** (Assist) and **phone notifications**: French and English only.
- **Non-administrator users** can control the robot, but the Schedules tab and map changes are for administrators only.
- **Voice packs**, and **patrols and predefined points** on camera models: not in the interface (no catalogue of packs; patrols are tied to the video), but [actions](FEATURES.md#16-actions-for-your-automations) exist.

## Development

Build, tests and checks: [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

Dreame Control is released under the [MIT licence](LICENSE).

The robot driver (communication and map decoding) comes from
[Tasshack/dreame-vacuum](https://github.com/Tasshack/dreame-vacuum) (MIT
licence, see `upstream/LICENSE`). The paid *Dreame Vacuum Card* is **not**
included. This project is not affiliated with or endorsed by Dreame
Technology.

This driver includes resources from the Dreame app (fonts, icons and map
images), as provided by the upstream project; they remain the property of their
authors. The interface uses [Lit](https://lit.dev) (BSD-3-Clause) and the
[Material Design Icons](https://pictogrammers.com) (Apache-2.0): see
`THIRD_PARTY_NOTICES`.
