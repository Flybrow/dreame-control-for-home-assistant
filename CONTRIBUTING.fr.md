# Développer Dreame Control

[![English](https://img.shields.io/badge/lang-English-lightgrey)](CONTRIBUTING.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-blue)](CONTRIBUTING.fr.md)

Construction, tests et vérifications. Pour les fonctions, voir le
[README](README.fr.md) et [FEATURES.fr.md](FEATURES.fr.md) ; bugs et idées
sont les bienvenus dans les [issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

- `scripts/sync_upstream.py [tag]` régénère le backend de l'appareil depuis
  Tasshack/dreame-vacuum (version dans `upstream/VERSION`, commit vérifié dans
  `upstream/COMMIT`), sans la carte payante ; chaque transformation
  (`scripts/upstream_patches/`, un module par sujet) est vérifiée et échoue
  clairement si l'amont change.
- Interface : `frontend/` (TypeScript + Lit) : `npm ci && npm run build`. Le
  bundle est versionné dans `custom_components/dreame_control/control/www/` :
  un point d'entrée chargé sur chaque page de Home Assistant, servi sous
  `/dreame_control_static/<empreinte>/dreame-control.js`, et des morceaux
  chargés à la demande (`chunks/`, langues et onglets moins utilisés). Le build
  échoue en cas de dépendance circulaire entre modules.
- **Vérifications** : `scripts/check.sh` lance les vérifications locales
  (types, tests de l'interface avec Vitest — dont des tests de composants dans
  un DOM, `frontend/test/dom/` — et leur couverture, bundle à jour, analyse statique ruff, tests
  pytest ; `CHECK_SYNC=1` ajoute le contrôle du code amont généré).
  Pour les tests Python : `pip install -r requirements_test.txt pytest-homeassistant`, qui installe aussi Home
  Assistant, puis `pip install $(python scripts/import_check.py --conversation)` pour ceux des commandes
  vocales (ignorés sans cela).
  Le CI fait de même, plus hassfest et la validation HACS, avec les tests Python
  sur la **dernière** version publiée de Home Assistant et sur la version
  minimale annoncée (2026.10). Il charge aussi l'intégration avec cette dernière
  version et les seules bibliothèques annoncées (`scripts/import_check.py`), et
  vérifie que le code amont généré correspond au script de synchro ; il tourne
  aussi chaque semaine sans nouveau commit.
  Couverture des tests : `npm run coverage` (dans `frontend/`) affiche celle de
  l'interface par fichier, `pytest --cov` celle du serveur (code propre au
  projet, pas le code amont généré) ; `scripts/check.sh` et le CI échouent sous
  les planchers fixés dans `frontend/vitest.config.mjs` et `.coveragerc`, à
  relever quand des tests sont ajoutés. Un test Python bloqué échoue au bout de
  60 s (`pytest.ini`). Un test de contrat vérifie que
  chaque commande et action appelée par l'interface existe côté serveur, un
  autre que les fichiers de workflow du CI sont valides, et un troisième que la
  documentation suit le code (version minimale de Home Assistant, actions,
  images, liens, mêmes parties en français et en anglais).
- **Comparaison visuelle** (CI, job `visual`) : 13 scènes du mode démo
  (`frontend/demo/visual.mjs`) comparées aux images de référence de
  `frontend/visual/baseline/` ; le CI échoue au-delà de 0,1 % de pixels
  différents, ou de 60 dans un même carré de 40 pixels de côté (un bouton
  disparu), et joint les captures et les différences. Les références sont
  produites par le CI (Ubuntu 24.04, Chrome de Puppeteer à version fixe) : après
  un changement voulu de l'interface, `scripts/visual_baseline.sh` reprend les
  captures du dernier passage en échec ; les regarder avant de les commiter.
  `npm run visual` compare aussi en local (les polices diffèrent hors du CI).
- Démo avec un logement fictif : `npm run build`, puis servir `frontend/demo/`
  et ouvrir `index.html?dark=1` (`&narrow=1`, `&tab=1`, `&lang=en`, `&card=1`,
  `&loading=1`…). La même démo est publiée en ligne sur GitHub Pages par
  `.github/workflows/demo.yml`, à chaque envoi sur `main` qui touche
  `frontend/` (ou à la main depuis l'onglet Actions).
- **Images des README**, après `npm run build` : `npm run shots` régénère les
  captures (français et anglais) et signale toute erreur JavaScript, une carte vide, un message
  d'erreur ou un mauvais onglet (`SHOTS_DIR=<dossier>` pour écrire ailleurs).
  `python scripts/make_header.py` (avec Pillow et uharfbuzz) régénère l'en-tête
  animé et `assets/social-preview.png`, l'aperçu du dépôt, à envoyer à la main
  dans ses réglages GitHub. Un Chrome sans fenêtre et les polices sont
  téléchargés la première fois ; `BROWSER=<chemin>` pour utiliser un autre
  navigateur. `python scripts/make_readme_icons.py` (avec uharfbuzz) régénère
  les boutons et les icônes.
- **Mise en page des README** : en HTML, pour que textes, icônes et tableaux
  tombent sur les mêmes lignes sur GitHub (thème clair ou sombre, téléphone).
  Un `<tbody>` par ligne de tableau (sinon GitHub grise une ligne sur deux) ; un
  `<p></p>` vide pour équilibrer le bas d'une case ; `width="2000"` pour qu'un
  tableau prenne toute la largeur ; des `&nbsp;` après le titre le plus long
  d'une colonne, dont la largeur ne compte pas l'icône sur téléphone.
  Le Marketplace de Home Assistant affiche aussi cette page : les parties entre
  `<!-- ha-marketplace:exclude-start -->` et `<!-- ha-marketplace:exclude-end -->`
  n'y sont pas montrées, et les icônes y sont plus hautes que le texte jusqu'à la
  version 2026.12, qui ignore `align` sur les images. Adresses complètes pour les
  liens et les images : HACS ne complète pas celles écrites en HTML.
- `scripts/smoke_ha.py` : contrôle **en lecture seule** d'un Home Assistant
  après une mise à jour (carte, étage, conditions et dernières traces de toutes
  les programmations du Planning, journal) ; l'abonnement à la carte demande une carte au
  robot ; `HA_INSECURE=1` pour un certificat auto-signé. Jeton d'un compte
  **administrateur** requis : une lecture refusée est signalée comme problème.
  Les messages de Dreame Vacuum (s'il est installé) ne sont pas comptés.
