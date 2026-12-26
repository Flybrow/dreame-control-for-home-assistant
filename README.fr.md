[![Dreame Control pour Home Assistant : carte en direct en 2D ou 3D, éditeur de carte, programmations, réglages, entretien et historique (ouvre la démo en ligne)](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/header.svg)](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr)

# Dreame Control pour Home Assistant

[![English](https://img.shields.io/badge/lang-English-lightgrey)](README.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-blue)](README.fr.md) [![Démo en ligne](https://img.shields.io/badge/d%C3%A9mo-essayer%20en%20ligne-03a9f4)](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr) [![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5)](https://hacs.xyz/) [![Version](https://img.shields.io/github/v/release/Flybrow/dreame-control-for-home-assistant)](https://github.com/Flybrow/dreame-control-for-home-assistant/releases)

Intégration Home Assistant gratuite et tout-en-un pour les aspirateurs robots
Dreame (mais aussi MOVA, TROUVER et certains modèles Xiaomi), avec une
interface entièrement visuelle et une carte Lovelace : carte en direct,
nettoyage par pièce ou par zone, éditeur de carte, programmations, réglages,
entretien et historique — l'essentiel de l'appli mobile, aux couleurs de votre
Home Assistant.

**[Essayer la démo en ligne](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr)**
dans votre navigateur (logement fictif, rien à installer).

> **Version 1.7.0** ([nouveautés](CHANGELOG.fr.md)). Testée au quotidien sur un
> DreameBot D10 Plus ; les fonctions propres à d'autres modèles (caméra, lavage
> des serpillières, reconnaissance des tapis…) ne sont pas encore confirmées
> partout (voir [Testé](#testé)). Vos retours sont les bienvenus dans les
> [issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Fonctions

- **Carte en direct** en 2D ou 3D, le robot qui se déplace en douceur sur son
  trajet ; appui long sur une pièce pour la nettoyer ou ouvrir ses réglages.
- **Nettoyage** complet, par pièces (dans l'ordre où vous les touchez), par
  zones ou à un point, avec passages et réglages ; progression pièce par pièce
  et passage en cours ; télécommande.
- **Éditeur de carte** : zones interdites et sans serpillière, murs virtuels
  (30 dernières versions restaurables), tapis, seuils ; pièces (renommer,
  diviser, fusionner, ordre, réglages par pièce), étages, cartes de
  récupération, plan en fond, zones de nettoyage nommées.
- **Programmations** : automatisations Home Assistant (présence, déclencheurs
  et conditions en plus) ou programmations du robot, comme dans l'appli Dreame.
- **Réglages** groupés par thème avec recherche, **entretien** (usure des
  consommables, statistiques), **historique** avec qui a lancé chaque
  nettoyage, sa carte et son trajet.
- **Erreurs** expliquées avec leur solution, notifications sur téléphone,
  commandes vocales **Assist** (« nettoie la cuisine »).
- **Panneau latéral**, **carte Lovelace** et **tuile**, aux couleurs de votre
  thème, pour téléphone, tablette murale et PC ; plusieurs robots ; 6 langues.
- **Entités, actions et événements** pour vos automatisations et tableaux de
  bord, dont le capteur « Prochain nettoyage » et l'action `vacuum.clean_area`
  (selon vos pièces de Home Assistant).
- **Selon le modèle** : station (vidage, lavage et séchage des serpillières,
  alertes des réservoirs), photos des obstacles, carte Wi-Fi, raccourcis de
  l'appli Dreame.
- **Sauvegarde** dans un fichier : zones interdites et sans serpillière, murs,
  programmations Home Assistant.
- **Autonome** (pilote du robot inclus), et **bascule depuis Dreame Vacuum**
  qui garde vos identifiants d'entités, met à jour les programmations de Dreame
  Control et liste les changements à faire dans vos automatisations.

Tout, onglet par onglet, avec les conseils et le détail de chaque protection :
[FEATURES.fr.md](FEATURES.fr.md).

| Éditeur de carte | Planning | Téléphone |
|---|---|---|
| ![Éditeur](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/editor-dark.png) | ![Planning](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/planning-light.png) | ![Téléphone](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/phone-light.png) |

| Vue 3D | Réglages (avec recherche) | Tuile de tableau de bord |
|---|---|---|
| ![Vue 3D](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/3d-dark.png) | ![Réglages](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/settings-dark.png) | ![Tuile](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/tile-light.png) |

*Les captures montrent un logement fictif (mode démo).*

## Modèles compatibles

Les robots pris en charge par le pilote de
[Dreame Vacuum](https://github.com/Tasshack/dreame-vacuum), sur un compte
Dreamehome, Xiaomi Home, MOVAhome ou TROUVER : séries Dreame Aqua, C, D, F,
GoVac, L, M, Master, Matrix, P, S, W, X et Z (D10 Plus, L10s Ultra, L40 Ultra,
X40 Ultra, X50 Ultra, Matrix10 Ultra, Aqua10 Ultra Roller…), robots MOVA et
TROUVER, et une partie des Xiaomi (Mi Robot Vacuum-Mop, X10+, X20+, S10+, M40,
Omni…) — [liste complète avec les codes de modèle, et modèles non pris en charge](https://dreame-vacuum.tasshack.com/guide/more/supported-devices).
Testé au quotidien sur un **DreameBot D10 Plus** : l'interface s'adapte à ce
que chaque modèle annonce ; signalez tout souci avec le vôtre dans les
[issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Installation

1. HACS → rechercher **Dreame Control**. S'il n'apparaît pas encore (inclusion
   au catalogue par défaut en cours de validation) : *Dépôts personnalisés* →
   ajouter `https://github.com/Flybrow/dreame-control-for-home-assistant`, type *Intégration*.
2. Télécharger **Dreame Control**, redémarrer Home Assistant (version 2026.10
   ou plus récente).
3. *Paramètres → Appareils et services → Ajouter une intégration → Dreame Control*.
   - Si **Dreame Vacuum** est installé, choisir *Importer depuis Dreame
     Vacuum* : même appareil, mêmes identifiants de connexion, rien à saisir.
   - Sinon, se connecter avec un compte Dreamehome, Xiaomi Home, MOVAhome ou
     TROUVER, ou en connexion locale (robots de l'appli Xiaomi Home seulement :
     adresse IP et jeton ; sans compte, la carte n'est pas disponible).
4. Ouvrir **Dreame Control** dans la barre latérale, ou ajouter la carte
   `custom:dreame-control-card` ou la tuile `custom:dreame-control-tile-card`
   à un tableau de bord.

Dreame Control a son propre domaine (`dreame_control`) : il peut tourner à
côté de *Dreame Vacuum* le temps de l'essayer. **Retour en arrière** : tant que
vous n'avez pas lancé la bascule, supprimer Dreame Control suffit, Dreame
Vacuum n'est pas touché. **La bascule, elle, est définitive** : elle supprime
l'entrée Dreame Vacuum pour en reprendre les identifiants d'entités ; revenir
ensuite à Dreame Vacuum demande de le reconfigurer. Les programmations créées
par Dreame Control sont des automatisations (catégorie et étiquette « Dreame
Control ») : supprimez-les aussi si vous désinstallez, ainsi que la catégorie et
l'étiquette si vous n'en avez plus l'usage.

## Testé

| Fonction | État |
|---|---|
| Carte en direct, nettoyage pièces / zones, réglages, entretien, historique, programmations, éditeur (zones, murs), erreurs, notifications, télécommande, choix de la nouvelle carte après cartographie, restauration d'une carte de récupération, progression avec plusieurs passages | Testé (DreameBot D10 Plus) |
| Division / fusion de pièces, multi-étages, plusieurs robots, nettoyage à un point, image de fond, zones de nettoyage nommées (bouton, action, Assist, Planning), zone créée en touchant un meuble | À confirmer |
| Connexion avec un compte Dreamehome, MOVAhome ou TROUVER, connexion locale | À confirmer (testé avec un compte Xiaomi Home) |
| Station de lavage (lavage et séchage des serpillières, réservoirs), tapis (type et nettoyage par tapis), seuils, meubles, photos d'obstacles et obstacles ignorés, raccourcis (lancer, renommer, supprimer), réglages de serpillière par pièce, position du routeur sur la carte Wi-Fi, cartographie complète | Modèles équipés uniquement, à confirmer |

## Limites connues

- **Vidéo en direct** (modèles à caméra) : indisponible, Dreame la diffuse par un canal propriétaire et chiffré réservé à son appli.
- **Position du robot piloté à la main** : le robot ne la transmet pas, ni pendant la télécommande, ni une fois arrêté. La carte se remet à jour au prochain nettoyage ou à la prochaine cartographie.
- **Zones basses** : visibles sur la carte native seulement, et non modifiables (non pris en charge par le pilote du robot).
- **Zones en biais** (dessinées en biais dans l'appli Dreame, modèles récents) : affichées avec leur angle, mais redressées si vous enregistrez les zones depuis Dreame Control (le pilote du robot ne sait écrire que des zones droites ; un avertissement le rappelle avant l'enregistrement).
- **Édition des meubles du robot et des rideaux** (modèles qui en gèrent) : expérimentale, pas encore testée sur un vrai robot (confirmation demandée avant l'envoi). Les zones de nettoyage nommées ne sont pas concernées : rien n'est envoyé au robot.
- **Commandes vocales** (Assist) et **notifications sur téléphone** : en français et en anglais seulement.
- **Comptes non administrateurs** : ils pilotent le robot, mais le Planning et les modifications de la carte sont réservés aux administrateurs.
- **Packs de voix**, et **patrouilles et points prédéfinis** des modèles à caméra : absents de l'interface (pas de catalogue des packs ; patrouilles liées à la vidéo), mais des [actions](FEATURES.fr.md#16-actions-pour-vos-automatisations) existent.

## Développement

Construction, tests et vérifications : [CONTRIBUTING.fr.md](CONTRIBUTING.fr.md).

## Crédits

Dreame Control est distribué sous [licence MIT](LICENSE).

Le pilote du robot (communication et décodage des cartes) provient de
[Tasshack/dreame-vacuum](https://github.com/Tasshack/dreame-vacuum) (licence
MIT, voir `upstream/LICENSE`). La *Dreame Vacuum Card* payante n'est **pas**
incluse. Ce projet n'est ni affilié à Dreame Technology, ni approuvé par elle.

Ce pilote inclut des ressources de l'appli Dreame (polices, icônes et images de
la carte), telles que fournies par le projet amont ; elles restent la
propriété de leurs auteurs. L'interface utilise [Lit](https://lit.dev)
(BSD-3-Clause) et les [Material Design Icons](https://pictogrammers.com)
(Apache-2.0) : voir `THIRD_PARTY_NOTICES`.
