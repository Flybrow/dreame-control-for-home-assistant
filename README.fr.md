# Dreame Control pour Home Assistant

[![English](https://img.shields.io/badge/lang-English-lightgrey)](README.md) [![Français](https://img.shields.io/badge/lang-Fran%C3%A7ais-blue)](README.fr.md) [![Démo en ligne](https://img.shields.io/badge/d%C3%A9mo-essayer%20en%20ligne-03a9f4)](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr) [![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5)](https://hacs.xyz/) [![Version](https://img.shields.io/github/v/release/Flybrow/dreame-control-for-home-assistant)](https://github.com/Flybrow/dreame-control-for-home-assistant/releases)

Intégration Home Assistant gratuite et tout-en-un pour les aspirateurs robots
Dreame (et les modèles MOVA, TROUVER et Xiaomi Mi Home), avec une interface
entièrement visuelle et une carte Lovelace : carte en direct, nettoyage par
pièce ou par zone, éditeur de carte, programmations, réglages, entretien et
historique — tout ce que fait l'appli mobile, aux couleurs de votre Home
Assistant.

![Carte en direct, nettoyage par pièce, vue 3D, éditeur de carte, programmations et réglages](https://raw.githubusercontent.com/Flybrow/dreame-control-for-home-assistant/main/assets/demo.gif)

**[Essayer la démo en ligne](https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr)**
dans votre navigateur (logement fictif, rien à installer).

> **Version 1.6.6.** Testée au quotidien sur un DreameBot D10 Plus ; les
> fonctions propres à d'autres modèles (caméra, lavage des serpillières,
> reconnaissance des tapis…) ne sont pas encore confirmées partout (voir
> [Testé](#testé)). Vos retours sont les bienvenus dans les
> [issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Fonctions

- **Carte en direct** en 2D ou 3D, le robot qui se déplace en douceur sur son
  trajet ; appui long sur une pièce pour la nettoyer ou ouvrir ses réglages.
- **Nettoyage** complet, par pièces (dans l'ordre où vous les touchez), par
  zones ou à un point, avec passages et réglages ; progression pièce par pièce
  et passage en cours ; télécommande.
- **Éditeur de carte** : zones interdites et sans serpillière, murs virtuels,
  tapis, seuils ; pièces (renommer, diviser, fusionner, ordre, réglages par
  pièce), étages, cartes de récupération, plan en fond, zones de nettoyage
  nommées ; chaque enregistrement des zones peut être restauré.
- **Programmations** : automatisations Home Assistant (présence, plus de
  déclencheurs et de conditions) ou programmations du robot, comme dans
  l'appli Dreame.
- **Réglages** groupés par thème avec recherche, **entretien** (consommables),
  **historique** avec qui a lancé chaque nettoyage et sa carte.
- **Erreurs** expliquées avec leur solution, notifications sur téléphone,
  commandes vocales **Assist** (« nettoie la cuisine »).
- **Panneau latéral**, **carte Lovelace** et **tuile**, aux couleurs de votre
  thème, pour téléphone, tablette murale et PC ; 6 langues.
- **Autonome** (couche appareil incluse), et **bascule depuis Dreame Vacuum**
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

Les robots pris en charge par la couche appareil de
[Dreame Vacuum](https://github.com/Tasshack/dreame-vacuum), sur un compte
Dreamehome, Xiaomi Mi Home, MOVAhome ou TROUVER : séries Dreame D, F, L, S, W,
X et Z (D10 Plus, L10s Ultra, L20 Ultra, L40 Ultra, X40 Ultra, X50 Ultra,
Z10 Pro…), Xiaomi Mi Robot Vacuum-Mop, X10+, X20+ et Omni, robots MOVA et
TROUVER — [liste complète avec les codes de modèle](https://dreame-vacuum.tasshack.com/guide/more/supported-devices).
Testé au quotidien sur un **DreameBot D10 Plus** : l'interface s'adapte à ce
que chaque modèle annonce, et tout souci sur le vôtre est bienvenu dans les
[issues](https://github.com/Flybrow/dreame-control-for-home-assistant/issues).

## Installation

1. HACS → rechercher **Dreame Control**. S'il n'apparaît pas encore (inclusion
   au catalogue par défaut en cours de validation) : *Dépôts personnalisés* →
   ajouter `https://github.com/Flybrow/dreame-control-for-home-assistant`, type *Intégration*.
2. Télécharger **Dreame Control**, redémarrer Home Assistant (version 2026.10
   ou plus récente).
3. *Paramètres → Appareils et services → Ajouter une intégration → Dreame Control*.
   - Si **Dreame Vacuum** est installé, choisir *Importer depuis Dreame
     Vacuum* : même appareil et mêmes identifiants, rien à saisir.
   - Sinon, se connecter avec un compte Dreamehome, Xiaomi Home, MOVAhome ou
     TROUVER, ou en connexion locale (adresse IP et jeton du robot ; sans
     compte, la carte n'est pas disponible).
4. Ouvrir **Dreame Control** dans la barre latérale, ou ajouter la carte
   `custom:dreame-control-card` ou la tuile `custom:dreame-control-tile-card`
   à un tableau de bord.

Dreame Control a son propre domaine (`dreame_control`) : il peut tourner à
côté de *Dreame Vacuum* le temps de l'essayer. **Retour en arrière** : tant que
vous n'avez pas lancé la bascule, supprimer Dreame Control suffit, Dreame
Vacuum n'est pas touché. **La bascule, elle, est définitive** : elle supprime
l'entrée Dreame Vacuum pour en reprendre les identifiants ; revenir ensuite à
Dreame Vacuum demande de le reconfigurer. Les programmations créées par Dreame
Control sont des automatisations (catégorie et étiquette « Dreame Control ») :
supprimez-les aussi si vous désinstallez, ainsi que la catégorie et l'étiquette
si vous n'en avez plus l'usage.

## Testé

| Fonction | État |
|---|---|
| Carte en direct, nettoyage pièces / zones, réglages, entretien, historique, programmations, éditeur (zones, murs), erreurs, télécommande, choix de la nouvelle carte après cartographie, restauration d'une carte de récupération, progression avec plusieurs passages | Testé (DreameBot D10 Plus) |
| Division / fusion de pièces, multi-étages | À confirmer |
| Image de fond, zones de nettoyage nommées (bouton, action, Assist, Planning), zone créée en touchant un meuble | Nouveau, à confirmer (DreameBot D10 Plus) |
| Tapis (type et nettoyage par tapis), seuils, meubles, photos d'obstacles et obstacles ignorés, raccourcis (lancer, renommer, supprimer), réglages de serpillière par pièce, position du routeur sur la carte Wi-Fi, cartographie complète | Modèles équipés uniquement, à confirmer |

## Limites connues

- **Vidéo en direct** (modèles à caméra) : indisponible, Dreame la diffuse par un canal propriétaire et chiffré réservé à son appli.
- **Position du robot piloté à la main** : le robot ne la transmet pas (télécommande, arrêt). La carte se remet à jour au prochain nettoyage ou à la prochaine cartographie.
- **Zones basses** : affichées mais non modifiables (non pris en charge par le backend de l'appareil).
- **Zones en biais** (dessinées en biais dans l'appli Dreame, modèles récents) : affichées avec leur angle, mais redressées si vous enregistrez les zones depuis Dreame Control (le backend ne sait écrire que des zones droites ; un avertissement le rappelle avant l'enregistrement).
- **Édition des meubles du robot et des rideaux** (modèles qui en gèrent) : expérimentale, pas encore testée sur un vrai robot (confirmation demandée avant l'envoi). Les zones de nettoyage nommées ne sont pas concernées : rien n'est envoyé au robot.
- **Commandes vocales** (Assist) : phrases en français et en anglais.
- **Packs de voix, patrouilles et points prédéfinis** (modèles à caméra) :
  non proposés (pas de catalogue des packs ; patrouilles liées à la vidéo).

## Développement

Construction, tests et vérifications : [CONTRIBUTING.fr.md](CONTRIBUTING.fr.md).

## Crédits

Le backend de communication avec l'appareil et de décodage des cartes provient
de [Tasshack/dreame-vacuum](https://github.com/Tasshack/dreame-vacuum) (licence
MIT, voir `upstream/LICENSE`). La *Dreame Vacuum Card* payante n'est **pas**
incluse. Ce projet n'est ni affilié à Dreame Technology, ni approuvé par elle.

Le backend inclut, tels que fournis par le projet amont, des ressources de
l'appli Dreame (polices, icônes et images de la carte) ; elles restent la
propriété de leurs auteurs. L'interface utilise [Lit](https://lit.dev)
(BSD-3-Clause) et les [Material Design Icons](https://pictogrammers.com)
(Apache-2.0) : voir `THIRD_PARTY_NOTICES`.
