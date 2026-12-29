# Developing Dreame Control

[![English](https://img.shields.io/badge/lang-English-blue)](CONTRIBUTING.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-lightgrey)](CONTRIBUTING.fr.md)

Build, tests and checks. For the features, see the [README](README.md) and
[FEATURES.md](FEATURES.md); bugs and ideas are welcome in the
[issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

- `scripts/sync_upstream.py [tag]` regenerates the device backend from
  Tasshack/dreame-vacuum (version in `upstream/VERSION`, commit checked against
  `upstream/COMMIT`), without the paid card; each transformation
  (`scripts/upstream_patches/`, one module per topic) is checked and fails
  loudly if upstream changes.
- Interface: `frontend/` (TypeScript + Lit): `npm ci && npm run build`. The
  bundle is committed in `custom_components/dreame_control/control/www/`: an
  entry loaded on every Home Assistant page, served under
  `/dreame_control_static/<fingerprint>/dreame-control.js`, and chunks loaded on
  demand (`chunks/`, languages and less used tabs). The build fails on a
  circular dependency between modules.
- **Checks**: `scripts/check.sh` runs the local checks (types, interface tests
  with Vitest — including component tests in a DOM, `frontend/test/dom/` — and
  their coverage, bundle up to date, ruff static analysis, pytest; `CHECK_SYNC=1`
  adds the generated upstream code check). For the Python tests:
  `pip install -r requirements_test.txt pytest-homeassistant`, which also
  installs Home Assistant, then
  `pip install $(python scripts/import_check.py --conversation)` for those of the
  voice commands (skipped without it). CI does the same, plus hassfest and HACS validation,
  with the Python tests on the **latest** Home Assistant release and on the
  announced minimum version (2026.10). It also loads the integration with that
  latest release and only the libraries it declares
  (`scripts/import_check.py`), and checks that the generated upstream code
  matches the sync script; it also runs weekly without new commits.
  Test coverage: `npm run coverage` (in `frontend/`) shows the interface's per
  file, `pytest --cov` the server's (project code only, not the generated
  upstream code); `scripts/check.sh` and CI fail below the floors set in
  `frontend/vitest.config.mjs` and `.coveragerc`, to be raised when tests are
  added. A stuck Python test fails after 60 s (`pytest.ini`). A contract test
  checks that every command and action called by the interface exists on the
  server, another that the CI workflow files are valid, and a third that the
  documentation follows the code (minimum Home Assistant version, actions,
  images, links, same parts in French and English).
- **Visual comparison** (CI, `visual` job): 13 demo-mode scenes
  (`frontend/demo/visual.mjs`) compared with the reference images in
  `frontend/visual/baseline/`; CI fails above 0.1 % of differing pixels, or above
  60 within a same 40-pixel square (a missing button), and attaches the
  screenshots and diffs. References are produced by CI (Ubuntu
  24.04, Puppeteer's pinned Chrome): after an intended interface change,
  `scripts/visual_baseline.sh` takes the screenshots of the last failed run;
  look at them before committing. `npm run visual` also compares locally (fonts
  differ outside CI).
- Demo with a fictional home: `npm run build`, then serve `frontend/demo/` and
  open `index.html?dark=1` (`&narrow=1`, `&tab=1`, `&lang=en`, `&card=1`,
  `&loading=1`…). The same demo is published online on GitHub Pages by
  `.github/workflows/demo.yml`, on every push to `main` that touches
  `frontend/` (or by hand from the Actions tab).
- **README images**, after `npm run build`: `npm run shots` regenerates the
  screenshots (French and English) and reports any JavaScript error, a blank map, an error message or a
  wrong tab (`SHOTS_DIR=<folder>` to write elsewhere).
  `python scripts/make_header.py` (with Pillow and uharfbuzz) regenerates the
  animated header and `assets/social-preview.png`, the repository preview, to be
  uploaded by hand in its GitHub settings. A windowless Chrome and the fonts are
  downloaded the first time; `BROWSER=<path>` to use another browser.
  `python scripts/make_readme_icons.py` (with uharfbuzz) regenerates the buttons
  and the icons.
- **README layout**: in HTML, so that texts, icons and tables line up on GitHub
  (light or dark theme, phone). One `<tbody>` per table row (otherwise GitHub
  greys every other row); an empty `<p></p>` to balance the bottom of a cell;
  `width="2000"` to make a table take the full width; `&nbsp;`s after the longest
  title of a column, whose width does not count the icon on a phone.
  The Home Assistant Marketplace shows this page too: the parts between
  `<!-- ha-marketplace:exclude-start -->` and `<!-- ha-marketplace:exclude-end -->`
  are left out there, and icons sit higher than the text up to version 2026.12,
  which ignores `align` on images. Full addresses for links and images: HACS does
  not complete those written in HTML.
- `scripts/smoke_ha.py`: **read-only** check of a Home Assistant after an
  update (map, floor, conditions and last traces of every schedule of the
  Schedules tab, log); the map
  subscription asks the robot for a map; `HA_INSECURE=1` for a self-signed
  certificate. An **administrator** token is required: a refused read is
  reported as a problem. Messages from Dreame Vacuum (if installed) are not
  counted.
