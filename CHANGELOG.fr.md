# Journal des modifications

## 1.7.3 — 2026-12-29

Suites de la relecture de l'intégration pour HACS, puis d'un nouvel audit complet. Chaque défaut a été reproduit avant d'être corrigé, et a maintenant son test.

- **À savoir avant de mettre à jour** :
  - **Commande refusée par le robot, ou restée sans réponse** : l'action de Home Assistant échoue et le dit, qu'il s'agisse d'un réglage, d'un bouton, d'un nettoyage ou d'une modification de la carte. La plupart passaient pour réussies. Une automatisation ou un script à vous s'arrête donc à cette étape, comme pour toute action de Home Assistant ; avec `continue_on_error: true`, il continue (les programmations de Dreame Control le font déjà pour les réglages).
  - **Assist** : les phrases ne commandent plus que les robots exposés à Assist (*Paramètres → Assistants vocaux → Exposer* ; un aspirateur l'est d'office). « Lance l'aspirateur », « Arrête l'aspirateur » et « Renvoie l'aspirateur à la base » marchent quand le robot est le seul aspirateur exposé, toutes marques confondues.
  - **Nom de l'aspirateur** : celui de son appareil, une seule fois (« Robot », et non plus « Robot  Robot »). Les commandes vocales de Home Assistant le trouvent maintenant à ce nom. Si vous aviez donné une pièce à cette entité plutôt qu'à son appareil, Home Assistant le signale dans *Paramètres → Système → Réparations* et dit quoi faire.
  - **Caméras de la carte** : leur état est celui de toute caméra, et non plus l'heure de la carte, qui ajoutait une ligne à l'historique toutes les quelques secondes pendant un nettoyage. Cette heure reste dans l'attribut `updated_at`.
  - **Action `vacuum_set_obstacle_ignore`** (ignorer un obstacle) : réservée aux administrateurs quand un utilisateur l'appelle, comme les autres modifications de la carte. Les automatisations peuvent toujours s'en servir.
  - **Action `vacuum_set_low_lying_area`** retirée : le robot la refusait toujours.
- **Home Assistant plus réactif** : fuseaux horaires, icônes de la carte, liste des modèles et phrases Assist sont préparés en arrière-plan, au lieu de bloquer Home Assistant un court instant au démarrage ou à chaque étage ajouté. Les réglages des pièces ne recopient plus toute la carte à chaque message du robot.
- **Connexion** :
  - Une automatisation qui met à jour les entités (`homeassistant.update_entity`) pendant que le robot est hors du Wi-Fi ne le laisse plus en erreur jusqu'au rechargement de l'intégration.
  - Compte refusé (mot de passe changé…) : un robot commandé en local reste utilisable même après un redémarrage de Home Assistant. S'il était éteint à ce moment-là, reconnectez-vous au compte, ou rechargez l'intégration une fois le robot allumé.
  - Compte injoignable au démarrage, ou carte d'un étage impossible à télécharger : les entités des étages et des pièces ne disparaissent plus, et ce qui manque est redemandé aux relevés suivants, puis toutes les dix minutes.
  - Rechargement, suppression ou arrêt de Home Assistant : le robot est quitté tout de suite. Si le serveur de Dreame ne répondait pas, l'attente pouvait durer 40 secondes. Un chargement raté ne laisse plus de connexion ouverte.
  - Comptes Dreame, Mova et Trouver : l'adresse du serveur est demandée au DNS de votre réseau, plus à un service extérieur.
  - Ajout d'un robot par son adresse et son jeton : un jeton incomplet est signalé comme tel, et une erreur inattendue n'est plus présentée comme un robot injoignable.
- **Carte en direct des robots récents** : elle ne perd plus le reste d'une mise à jour (trajet, sol nettoyé) quand un obstacle est détecté ou qu'une pièce n'a pas pu être nettoyée, et se lit en entier quand le robot propose des seuils ou passe par des étapes. Un obstacle ou une zone basse que le robot retire disparaît aussitôt.
- **Vie privée** :
  - Le plan du logement et les informations du Wi-Fi ne sont plus enregistrés dans l'historique de Home Assistant.
  - Le journal de débogage et le fichier de diagnostic, souvent joints à un signalement public, ne contiennent plus le plan du logement, le nom des pièces, des étages et des zones, le Wi-Fi, la ville, ni les identifiants du compte cachés dans les noms de fichiers. La carte n'y est décrite qu'en chiffres.
  - Les liens des images de la carte changent toutes les 5 minutes, comme pour toute caméra (toutes les heures avant).
  - Sauvegarde de la carte téléchargée : le fichier porte son étage et sa date, et non plus les identifiants du compte et du robot.
- **Entités et actions** :
  - Aspirateur : puissance d'aspiration et statut traduits dans la fenêtre de Home Assistant (« turbo » et « sleeping » restaient en anglais).
  - Raccourci : quand le robot refusait son nouveau nom, plus aucune entité ne se mettait à jour ensuite.
  - Restauration d'une carte, auto-réparation de la base ou séchage que le robot n'a pas lancé : ils ne s'affichent plus en cours. Après une restauration restée sans réponse, la suivante était refusée.
  - Robot commandé en local (appli Xiaomi Home) qui ne répond pas : l'action le dit, au lieu d'une « erreur inconnue ».
  - Actions qui prennent une valeur par pièce (`vacuum_set_segment_type`, `vacuum_set_floor_material`, `vacuum_set_mop_type`, `vacuum_set_walls`) : un numéro de pièce écrit sans guillemets est compris. Une valeur mal formée fait refuser toute l'action, au lieu d'être ignorée ou de n'en appliquer qu'une partie.
  - `vacuum.clean_area` avec des pièces d'un autre étage : l'action le dit, au lieu de réussir sans que le robot bouge. Tant que la carte d'un étage manque, elle est refusée et le dit, au lieu de risquer de nettoyer les pièces d'un autre.
  - Réparation « les pièces ont changé » : plus créée à tort au démarrage, et retirée quand les pièces sont de nouveau les mêmes (à partir de Home Assistant 2027.1).
  - Aspirateurs exclus de la cible d'une action (Home Assistant 2026.11) : le nettoyage d'une zone nommée et l'Agenda en tiennent compte.
  - Robot éteint quand Home Assistant démarre : les actions de l'intégration sont connues quand même. Une automatisation lancée à ce moment-là était signalée comme ayant une action inconnue, à retirer.
  - `vacuum_call_action` et `vacuum_set_property` n'acceptent que des commandes du robot. N'importe quelle fonction interne pouvait être appelée par son nom, même celle qui coupe la connexion. Leurs messages d'erreur citent le nom demandé, et non un numéro interne.
  - Une vingtaine d'actions n'avaient ni nom ni description dans l'éditeur d'automatisations : elles en ont, en 6 langues. Remise à zéro du canal d'eau sale : l'option proposée était refusée.
  - Prochain nettoyage : une automatisation dont aucun jour n'est coché n'est plus annoncée, Home Assistant ne la lance jamais.
  - Dates des nettoyages et des sauvegardes de carte : au fuseau réglé dans Home Assistant, et non plus à celui du système (UTC dans un conteneur où il n'est pas réglé). Celles du premier et du dernier nettoyage ne sont plus décalées d'une heure quand l'heure a changé depuis (été, hiver).
  - Plusieurs robots : les limites d'un réglage (surface avant auto-nettoyage…) sont celles de chaque robot, et suivent ses changements.
  - Fenêtre de la caméra de la carte : plus d'erreur à l'ouverture. Volume : l'icône est juste dès le démarrage (elle montrait « muet »).
  - Robot supprimé : ses notifications partent avec lui.
- **Interface** :
  - Modification de la carte refusée par le robot : elle est dite refusée, au lieu de « envoyé, pas encore confirmé ».
  - Le prochain nettoyage affiché dans l'Agenda est celui du capteur « Prochain nettoyage », pour tous les utilisateurs.
  - Utilisateur non administrateur : l'onglet Carte & zones, vide pour lui, n'est plus montré.
  - Bascule depuis Dreame Vacuum : une automatisation à vous qui contient une étape copiée d'une programmation de Dreame Control n'est plus prise pour l'une des siennes. Interrompue (fenêtre fermée, Home Assistant redémarré), elle reprend sans oublier ce qui reste à corriger ; finie, elle n'est plus proposée. Les alias vocaux que vous aviez retirés ne reviennent plus. Automatisations illisibles sur le moment (Home Assistant qui démarre, connexion coupée) : la carte le dit, et leur correction reste proposée.
  - Sauvegarde dans un fichier : refusée si une automatisation du robot ne peut pas être lue, au lieu d'être incomplète sans le dire. Import : une programmation complétée dans Home Assistant pendant ce temps garde ses ajouts. Programmations du robot : jamais réécrites d'après une ancienne copie quand il ne répond pas.
  - Restaurer une version des zones : une zone en biais revient droite, agrandie au rectangle qui la contient, et un message le dit avant. Elle revenait couchée, à côté de ce qu'elle protégeait ; c'est encore le cas des versions gardées avant cette mise à jour.
  - Consommable à remplacer : l'alerte n'est plus perdue si aucun téléphone n'est encore choisi. Un seuil changé dans les Réglages vaut aussitôt pour toute la page.
  - Connexion à Home Assistant perdue pendant une action : l'erreur est dite clairement, au lieu d'un code.
  - Message « mise à jour disponible » : il peut être fermé.
- **Code** : les derniers restes de la carte payante de Dreame Vacuum et le code sans usage sont retirés ; le programme de nettoyage de la carte et la table des modèles, que le pilote d'origine garde encodés, sont livrés en clair. Messages du journal en anglais, comme ceux de Home Assistant ; les erreurs que le pilote d'origine passait sous silence y sont. Bibliothèques : versions minimales précisées. Licences des polices de la carte ajoutées aux mentions.

## 1.7.2 — 2026-12-27

- **README repensé** : textes plus courts, une icône par fonction (dans le style de l'en-tête), installation en trois étapes (un lien direct ouvre chacune des deux premières dans Home Assistant), marques et modèles en un coup d'œil. Le détail (déjà équipé de Dreame Vacuum, ce qui est testé, limites, désinstallation, captures) se déplie à la demande.
- **Installation par le Marketplace** expliquée dans la documentation : depuis Home Assistant 2026.11, il remplace HACS et rien n'est à installer avant.

## 1.7.1 — 2026-12-27

- **Champs d'heure et listes de choix** (Planning, Réglages) : clairs ou sombres comme le thème affiché, et non plus comme le réglage de l'ordinateur. Quand les deux étaient différents, l'icône d'horloge était noire sur fond noir, ou blanche sur fond blanc.
- **Carte avec un thème personnalisé** : ses couleurs suivent aussi un thème sombre qui ne déclare pas de variante sombre, ou le thème propre à une vue du tableau de bord. Les pièces restaient claires sur fond sombre (trajet presque invisible), ou sombres sur fond clair (murs extérieurs presque invisibles).
- **Démo en ligne** : les onglets Réglages et Entretien s'affichent en entier (un message d'erreur prenait la place d'une partie des Réglages ; les consommables et le graphique d'activité manquaient dans Entretien).
- **Documentation** : en-tête animé du README (à la place du GIF), captures d'écran à jour ; README complété : séries de robots prises en charge, connexion locale réservée aux robots de l'appli Xiaomi Home, sauvegarde dans un fichier, entités et actions, ce qui est testé ou non, limites.

## 1.7.0 — 2026-12-26

- **Correction — « Nettoyage terminé » en double après « Arrêter » ou « Retour à la base »** : pendant son retour, le robot annonce encore la tâche que Home Assistant vient d'arrêter, et un relevé demandé juste avant l'ordre pouvait arriver après lui. Dans les deux cas, le nettoyage semblait repartir (surface et durée remises à zéro), puis finir une deuxième fois. Il n'y a plus qu'une fin, même si le retour est mis en pause, ou le robot bloqué en chemin, puis repris ; un vrai départ pendant le retour est toujours vu.
- **Pilote du robot : Dreame Vacuum 2.0.5** (2.0.3 avant) :
  - **Comptes Dreame, Mova et Trouver** : départ, surface et carte de nouveau mis à jour en direct (l'intégration se connecte maintenant au même serveur que l'appli).
  - **5 modèles de plus**, dont MOVA P50 Pro Ultra et Aqua20 Pro Ultra Roller X.
  - **Nouveaux réglages** selon le modèle, dans l'onglet Réglages : nettoyage à économie d'énergie, détection renforcée par lumière active, identification des taches, franchissement d'obstacles et pied rétractable, alertes vocales réduites, sans mot d'activation, trappe inférieure.
  - **Noms de pièces par défaut** avec une seule majuscule, dans plusieurs langues (français, espagnol, italien…) : « Salle à manger » au lieu de « Salle À Manger ». Une automatisation ou un modèle qui compare l'ancien texte est à corriger ; les noms que vous avez choisis ne changent pas.
  - **Taches d'eau** : option `water_stain_cleaning` des actions `vacuum_clean_segment`, `vacuum_clean_zone` et `vacuum_clean_spot` (modèles qui la gèrent).
- **Comptes Dreame, Mova et Trouver, en complément de ce pilote** :
  - Adresse du serveur : le pilote la demande à un service DNS public, comme l'appli. Une adresse locale donnée par votre propre DNS (cloud local, Pi-hole, AdGuard) reste maintenant prioritaire, et si l'adresse obtenue ne répond plus, celle de votre DNS prend le relais. Le certificat du serveur est toujours vérifié.
  - Robot au repos : son état est relu dans le cloud une fois par minute, au lieu de toutes les 10 secondes.
  - Sauvegarde de carte : plus de « non confirmée » à tort quand le robot n'envoie pas ses messages en direct (son état est relu toutes les 3 secondes pendant la sauvegarde).
- **Audit complet du code** (bugs, erreurs silencieuses, sécurité, performances, mémoire). Chaque défaut a été reproduit avant d'être corrigé, et a maintenant son test. Le détail :
- **Nettoyage en cours** :
  - Recharge au milieu d'un nettoyage : « Arrêter » n'est plus grisé, le bouton principal dit « Reprendre », et choisir des pièces ou des zones demande confirmation avant de remplacer la tâche.
  - Pièces terminées et progression : suivies par Home Assistant même sans page ouverte, et gardées pendant une recharge ou un lavage des serpillières. Les pièces du nettoyage précédent ne restent plus cochées au départ du suivant.
  - Nombre de passages gardé après une courte coupure de connexion.
  - Après « Reprendre », l'écran ne repasse plus « en pause » pendant quelques secondes.
  - « Aller ici » : la carte montre la destination, et la progression n'affiche plus le pourcentage et les pièces d'un nettoyage de toute la maison.
  - Cartographie : annoncée comme telle au lieu de « à la base », avec le bouton « Base » pour faire rentrer le robot.
  - Fin de tâche annoncée (événement et notification) aussi pour un nettoyage de zone sur les robots sans « Aller à un point » (dont le D10 Plus), et après un redémarrage de Home Assistant en plein nettoyage.
  - Tuile : niveau de batterie et éclair de charge de retour. Robot indisponible : « — » au lieu d'une batterie à 0 % en rouge.
- **Planning** :
  - Programmation modifiée ou supprimée ailleurs (autre écran, éditeur de Home Assistant) pendant qu'elle est ouverte : plus jamais écrasée. Les deux modifications sont réunies ; si elles touchent la même chose, rien n'est enregistré et un message le dit.
  - Programmation qui coupe CleanGenius ou les réglages par pièce avant de choisir la puissance, le mode ou l'eau : elle démarre toujours et applique ces réglages (le nettoyage pouvait ne pas partir).
  - « Attendre que la maison soit vide » : l'étage, « Ne pas refaire si déjà nettoyé aujourd'hui » et les conditions sont vérifiés de nouveau au moment de partir.
  - « Ne pas refaire si déjà nettoyé aujourd'hui » : un départ annulé (0 min, 0 m²) ne compte plus comme un nettoyage.
  - Ces trois points s'appliquent aux programmations existantes à leur prochain enregistrement. Une condition changée ensuite dans l'éditeur de Home Assistant demande aussi un nouvel enregistrement ici : la liste le signale (« à réenregistrer »).
  - Réglage momentanément indisponible : ses vrais choix restent proposés et la valeur enregistrée est gardée (l'éditeur proposait « unavailable », et une restauration effaçait la puissance).
  - Programmation retouchée dans l'éditeur de Home Assistant : une étape qui y est désactivée n'est plus montrée comme active ; une condition réactivée, ou un court moment où Home Assistant ne répond pas, ne la font plus passer pour « Personnalisée ».
  - Programmation ouverte pendant que la précédente s'enregistre, ou dont l'étage s'affiche ensuite : elle garde vos modifications, ses pièces et ses zones.
  - « Prochain nettoyage » : compte les programmations du robot, l'action `vacuum.clean_area` et les répétitions ; ne se trompe plus de robot, d'étage (robot injoignable) ni de plage horaire. L'Agenda fait de même ; avec deux robots, une automatisation qui démarre l'autre n'y est plus annoncée.
  - Heures données par une entité (`input_datetime`…) et attentes en secondes : décrites correctement dans la liste.
- **Carte et éditeur** :
  - Pincer pour zoomer avec un doigt posé sur une zone ou un meuble zoome la carte, au lieu de déplacer la forme.
  - Zone ajoutée pendant qu'un enregistrement est en cours, ou créée ailleurs (appli Dreame, autre écran) pendant une édition : gardée. Si la même forme a changé des deux côtés, rien n'est envoyé et un message le dit.
  - Forme changée ou annulée juste après un enregistrement, avant que la carte ne soit à jour : l'éditeur part de ce qui vient d'être envoyé. Une ancienne carte reçue en retard ne fait plus revenir ni disparaître une forme, et un seuil ajouté puis supprimé ne revient plus.
  - Tapis déplacé ou supprimé pendant son envoi : la modification est bien appliquée au tapis créé par le robot.
  - Changement d'étage refusé par le robot : l'interface reste sur son étage (les zones enregistrées ensuite partaient sur le mauvais). Nouvelle carte que le robot refuse de garder ou d'abandonner : le choix reste proposé.
  - Zones nommées d'une carte supprimée ou remplacée : montrées dans l'éditeur, où on peut les supprimer (leur nom restait pris).
  - Outil « Sans serpillière » proposé aussi aux robots avec station de lavage ou réservoir intégré.
  - Ancien nettoyage, version de récupération ou carte Wi-Fi ouverts pendant un nettoyage : leurs pièces ne sont plus marquées « terminée » ou « en cours ».
  - Robot sans carte : l'interface le dit, au lieu de rester sur « Chargement de la carte… ».
  - Cartographie rapide ou complète : plus proposée pendant une autre cartographie, ni pendant une recharge au milieu d'un nettoyage (elle y était refusée).
- **Sauvegarde et restauration** :
  - Le fichier contient aussi les programmations complétées dans l'éditeur de Home Assistant, et l'import dit ce qu'il n'a repris qu'en partie (condition, règle de présence, réglage).
  - Export avant l'arrivée de la carte : le message dit que ses zones et ses murs ne sont pas dans le fichier.
  - Restauration de carte acceptée puis ratée par le robot : l'échec est maintenant signalé.
  - Restauration ratée alors qu'un nettoyage vient de partir : l'étage n'est plus changé en pleine tâche.
  - Version restaurée sans avoir été affichée avant : la carte est à jour tout de suite.
- **Voix et zones nommées** :
  - Robot hors ligne : Assist et les zones nommées le disent, au lieu de répondre « C'est parti ».
  - Assist reconnaît les pièces par leur nom affiché (« Cuisine »), dès le démarrage de Home Assistant, et les zones dont le nom contient « zone ».
  - Pièces sans nom, et pièces des autres étages : nommées dans votre langue (« Pièce 3 » au lieu de « Room 3 »).
  - Étage du robot inconnu : une zone nommée d'un autre étage n'est plus lancée.
- **Notifications** :
  - « Reprendre » sur la notification d'une erreur réglée depuis ne lance plus un nettoyage complet.
  - Capteurs, roue, planche à laver… : « à nettoyer » au lieu de « à remplacer ».
  - Alerte ou téléphone changés sur un autre écran : plus remis à leur ancienne valeur par une page restée ouverte.
  - Connexion coupée pendant un changement : l'interrupteur revient à sa vraie valeur et l'erreur est affichée.
- **Comptes Xiaomi** :
  - Panne passagère des serveurs de Xiaomi : la carte repart toute seule (elle restait figée jusqu'au rechargement de l'intégration), et la panne n'est plus prise pour un mauvais mot de passe.
  - Session expirée pendant que la liste des appareils ne répond pas : l'adresse du robot est gardée (il devenait indisponible jusqu'au rechargement).
  - Compte refusé en cours de route (mot de passe changé, vérification redemandée) : Home Assistant demande de se reconnecter, au lieu de laisser la carte figée sans rien dire. Un robot commandé en local reste utilisable en attendant.
  - Demande de reconnexion en attente : « Ajouter une intégration » ne l'annule plus.
  - Robot déjà configuré ajouté de nouveau avec une autre adresse : l'intégration n'est rechargée qu'une fois (Home Assistant annonçait ne plus accepter l'ancienne façon de faire à partir de 2026.12).
- **Sécurité** :
  - Import d'une sauvegarde : une programmation dont un texte contient un modèle de Home Assistant (`{{ … }}`, `{% … %}`) est refusée (il aurait été exécuté à chaque départ), et seuls des réglages connus du robot sont repris.
  - Comptes Dreame, Mova et Trouver : durée et taille maximales pour l'ouverture d'une connexion chiffrée (un serveur défaillant pouvait bloquer l'intégration).
  - Adresse de téléchargement d'une carte, et contenu d'une carte illisible : plus jamais écrits au journal.
  - Action `vacuum_set_segment_type` (type d'une pièce) réservée aux administrateurs, comme les autres modifications de la carte.
- **Divers** :
  - Deux robots : celui qui démarre plus tard est repris tout seul, et la page ne passe plus sur l'autre.
  - Annonce d'une nouvelle version : affichée aussi sur une page ouverte avant la mise à jour où rien de Dreame Control n'avait encore été affiché ; en HTTPS, elle ne revient plus à tort après le rechargement.
  - Historique et Agenda : sur une page restée ouverte, le nettoyage qui vient de finir s'affiche en premier (il se plaçait en dernier). Un départ annulé puis un vrai départ dans la même minute donnent bien deux entrées.
  - Heures sur 12 ou 24 h, comme dans votre profil Home Assistant.
  - Historique : une recharge ou un lavage des serpillières au milieu d'un nettoyage n'est plus pris pour son arrêt (pauses, erreurs et personne qui l'a arrêté sont justes). Le motif d'interruption donné par le robot est traduit, et n'apparaît plus pour un nettoyage terminé.
  - Listes déroulantes des réglages et des tapis : montrent toujours la valeur réelle, même après un choix fait ici puis changé ailleurs.
  - Robot hors ligne : l'Entretien, l'Agenda et l'Historique le disent, au lieu de « tout va bien » et « aucun nettoyage ».
  - Cartes du robot : « Carte active » suit un changement d'étage fait ailleurs.
  - Télécommande : un deuxième doigt, ou la souris pendant un pilotage au clavier, ne change plus la direction, et lever ce doigt n'arrête plus le robot.
  - Tableau de bord déjà créé à l'adresse `dreame-control` : l'intégration démarre quand même, sans le panneau latéral (le journal dit pourquoi).
  - Bascule depuis Dreame Vacuum déjà désactivé : les entités que vous utilisiez sont activées.
  - Action `vacuum_delete_map` : le numéro de la carte est obligatoire (sans lui, elle échouait avec une erreur incompréhensible).
- **Performances et mémoire** :
  - Planning : dans une grande installation, jusqu'à 30 ms de calcul en moins à chaque changement d'état de Home Assistant, et éditeur ouvert 3 à 5 fois plus vite. Historique : environ 1,5 ms au lieu de 10 à chaque changement.
  - Fin d'un nettoyage : les cartes de l'historique ne sont plus toutes recopiées (jusqu'à 2 s de calcul).
  - « Prochain nettoyage » : plus recalculé à chaque déclenchement d'une automatisation. Image de la carte d'un robot déconnecté : dessinée seulement quand un écran la demande (et plus d'erreur 500 pour ses données de carte).
  - Intégration rechargée pendant une reconnexion (comptes Dreame), ou page quittée pendant son chargement : plus de connexion ni d'écoute laissées derrière.

## 1.6.7 — 2026-12-22

- Cloche de Home Assistant : plus de notification « Nettoyage terminé » en double quand le robot annonce son retour en charge et la fin de la tâche dans le même relevé. Dans ce cas, l'événement `dreame_control_task_status` de fin n'est plus envoyé deux fois non plus.

## 1.6.6 — 2026-12-15

- **Demandes de la revue HACS** :
  - **Mot de passe et jeton masqués** dans la configuration et la réauthentification, et jamais pré-remplis (le mot de passe enregistré n'est plus renvoyé au navigateur).
  - **Planning réservé aux administrateurs**, comme la configuration des automatisations dans Home Assistant. Les autres membres du foyer voient le prochain départ dans l'Agenda, grâce au nouveau capteur **« Prochain nettoyage »** (programmations de HA et du robot, avec le nom de la programmation), utilisable aussi dans les tableaux de bord et les automatisations.
  - **Bascule depuis Dreame Vacuum** : seules les programmations créées par Dreame Control sont mises à jour. Vos autres automatisations ne sont plus jamais modifiées : elles sont listées avec les changements exacts à faire (« ancien → nouveau ») et un lien pour les ouvrir dans Home Assistant.
  - **Comptes Dreame / Mova** : la connexion MQTT vérifie maintenant que le certificat du serveur porte bien son nom (ou est l'un de ceux des serveurs de Dreame), et plus seulement qu'il est signé par l'autorité de Dreame.
  - **Cartes compressées hors de la boucle principale** de Home Assistant (une carte avec ses ressources peut dépasser 1 Mo).
- **Vérifications du même type** :
  - Vue des ressources d'icônes sans authentification (pour la Dreame Vacuum Card, non reprise) retirée.
  - Réponses des cartes marquées « privées » : jamais gardées par un cache partagé (proxy inverse).
  - Adresses de téléchargement signées des cartes retirées du journal (la partie après « ? » n'y apparaît plus).
  - Chaînes du protocole cloud en clair dans le code (elles étaient compressées en base64).
  - Délai d'expiration sur le téléchargement de l'image du captcha Xiaomi.
  - Interface : un utilisateur pas encore connu de l'interface n'est plus traité comme administrateur (aucune fonction réservée appelée) ; import d'une sauvegarde : une programmation n'en remplace jamais une autre que celles de Dreame Control.
  - Bascule : après la bascule, les automatisations à modifier restent listées avec leurs changements jusqu'à « Ignorer ».
  - « Prochain nettoyage » juste aussi pendant l'heure doublée du retour à l'heure d'hiver.

## 1.6.5 — 2026-12-13

- **Corrections (audit)** :
  - Changement de robot pendant deux nettoyages : la progression (pourcentage, pièces cochées) du robot précédent ne reste plus affichée pour l'autre.
  - Planning : « Ouvrir dans HA » depuis l'éditeur demande confirmation s'il y a des modifications non enregistrées (elles étaient perdues sans prévenir).
  - Planning : une programmation dont la condition d'étage, l'heure ou le nettoyage ont été désactivés ou modifiés dans Home Assistant devient « personnalisée » au lieu d'être réécrite au prochain enregistrement (et l'Agenda n'annonce plus un départ qui n'aura pas lieu) ; de même pour une programmation dont l'heure a été remplacée dans HA par un autre déclencheur.
  - Agenda : une heure sautée au passage à l'heure d'été (02:30 le dernier dimanche de mars) n'est plus annoncée ce jour-là, comme Home Assistant.
  - Import d'une sauvegarde : une programmation différente seulement par ses zones nommées ou les entités de sa présence n'est plus ignorée comme doublon.
  - Tuile : avec plusieurs robots, le nom affiché, celui du bouton et le titre de la fenêtre sont toujours ceux du robot affiché.
  - Boutons des zones de nettoyage nommées : ils ne sont plus supprimés puis recréés à chaque démarrage de Home Assistant.
  - Carte en direct : plus de nouvelle animation inutile du robot quand son cap passe ±180° ; surface des pièces sans leurs murs (modèles qui les signalent) ; un geste sur une forme pendant l'arrivée d'une nouvelle carte ne marque plus l'éditeur comme modifié.
  - Carte d'un nettoyage passé : une erreur de rendu affiche son vrai message au lieu de « Unknown error ».
- **Notification « Nettoyage terminé » de Home Assistant** (cloche) : elle indique maintenant l'heure de fin, la surface et la durée (« Terminé à 15:43 : 21 m² en 34 min. »), pour distinguer plusieurs fins de nettoyage dans la liste. La fausse fin que le robot signale parfois au départ d'un nettoyage (0 m², 0 min) ne crée plus de notification, comme sur le téléphone. Langues de Home Assistant sans traduction de l'interface : « 15:43 · 21 m² · 34 min ».
- **Documentation** : FEATURES.fr.md décrit la progression avec plusieurs passages (et ses limites, dans Bon à savoir), les passages en tête des réglages du nettoyage, le robot qui suit son trajet et l'encadré des sections repliables de la carte Lovelace ; README : progression avec plusieurs passages testée sur le D10 Plus ; CONTRIBUTING.fr.md : publication de la démo en ligne.

## 1.6.4 — 2026-12-13

- **Correction — progression avec plusieurs passages** : le robot annonce la surface distincte nettoyée et fait ses passages pièce par pièce ; la surface ne bouge donc plus pendant les passages supplémentaires de chaque pièce, et la progression restait bloquée (vers 95 %, « reste ≈ 1 m² »). L'intégration retient maintenant les passages demandés quand le nettoyage est lancé depuis Home Assistant (interface, programmations, automatisations, quelle que soit la cible) et le temps passé sans hausse de surface : la progression continue d'avancer (passages supplémentaires estimés d'après la vitesse du premier, 99 % au plus avant la fin), avec « Passage 2/3 » pour une pièce ou « 3 passages » pour plusieurs. Lancé depuis l'appli Dreame ou une programmation du robot : « Passage supplémentaire en cours » quand la surface ne bouge plus depuis 5 minutes.
- **Robot de la carte en direct sur son vrai trajet** : entre deux positions envoyées par le robot (toutes les 2 à 4 s), il suit les points de son trajet au lieu d'une ligne droite (virages et demi-tours respectés, tourné dans le sens de la marche), et le trajet dessiné le suit image par image. Toujours environ une position de retard sur le robot réel, comme les données dont il dépend.
- **Passages rangés dans les réglages du nettoyage** (onglet Contrôle) : le nombre de passages est le premier élément de la section « Réglages du nettoyage » ; sur la carte Lovelace, le résumé de la section repliée l'indique (« Passages 2× · Turbo · … »).

## 1.6.3 — 2026-12-13

- **Carte Lovelace : sections repliables plus visibles** : les sections repliables (réglages du nettoyage, programmations Home Assistant et du robot, gestion des zones et de la carte) sont présentées dans un encadré teinté, avec la flèche dans une pastille ronde. La page Dreame Control ne change pas.
- **Dépôt renommé** en `Flybrow/dreame-control-for-home-assistant` (les anciens liens redirigent ; dépôt personnalisé HACS : rien à faire, ou le rajouter avec la nouvelle adresse). **Démo en ligne** dans le navigateur (logement fictif) : https://flybrow.github.io/dreame-control-for-home-assistant/?lang=fr. README raccourci, avec un aperçu animé et les modèles compatibles ; les conseils passent dans FEATURES.fr.md (Bon à savoir), le développement dans CONTRIBUTING.fr.md.

## 1.6.2 — 2026-12-12

- **Carte Lovelace : réglages du nettoyage repliés** (onglet Contrôle) : la section « Réglages du nettoyage » (aspiration, mode de nettoyage, eau…) est repliée par défaut, avec le résumé des valeurs actuelles sous son titre ; la toucher affiche les réglages. La page Dreame Control ne change pas.
- **Correction — noms des réglages** : après avoir renommé l'appareil du robot dans Home Assistant, les réglages affichaient son nom devant le leur (« Dreame D10 Plus Mode de nettoyage » au lieu de « Mode de nettoyage »).

## 1.6.1 — 2026-12-12

- **Nettoyage complet en plusieurs passages** (onglet Contrôle) : le nombre de passages est aussi proposé pour un nettoyage complet. Avec 2 ou 3 passages, toutes les pièces de l'étage affiché sont nettoyées, dans leur ordre (le robot ne répète pas son propre nettoyage complet ; les endroits hors des pièces ne sont pas nettoyés).

## 1.6.0 — 2026-12-12

- **Image de fond de la carte** (Carte & zones › Image de fond) : un plan de votre logement affiché sur la carte, par étage, sur tous vos écrans. Faites glisser sa poignée centrale pour la placer, tirez un coin pour la taille ; quart de tour, rotation fine, opacité, « Ajuster à la carte ». Gardée dans Home Assistant : le robot ne la voit pas.
- **Toucher un meuble ou un tapis en mode Zone** : la zone de nettoyage qui l'entoure est créée (toucher de nouveau la retire). Meubles du robot ou de Home Assistant, tapis dessinés ou détectés.
- **Zones de nettoyage nommées** (Carte & zones › Zone de nettoyage, tous les robots) : un nom est demandé à l'ajout, chaque zone se renomme dans la liste de l'outil et son nom peut s'afficher sur la carte (œil, masqué par défaut). Gardées dans Home Assistant (le robot ne les connaît pas), elles se lancent en les touchant en mode Zone, par leur **bouton** « Nettoyer `<nom>` » (une entité par zone), une **programmation** (« Zones nommées »), **Assist** (« Nettoie la zone canapé ») ou l'action `dreame_control.vacuum_clean_named_zone`. Les meubles déjà gardés dans Home Assistant deviennent des zones nommées d'après leur type. L'outil **Meubles** (type de meuble, enregistré dans le robot) reste proposé aux robots qui en gèrent.
- **Planning : plus d'options** : nombre de passages aussi pour un nettoyage complet (toutes les pièces de l'étage), et **réglages du robot** appliqués juste avant le nettoyage, selon le modèle (mode de nettoyage, eau, CleanGenius, trajet, renfort sur tapis, réglages personnalisés par pièce, ordre de nettoyage, serpillière…).
- **Zone : liste des meubles et tapis** sous « Ajouter une zone », à cocher pour créer leur zone, en plus du toucher sur la carte.
- **Planning : plus de déclencheurs et de conditions** pour les programmations Home Assistant. Déclencheurs : autres heures, quand tout le monde part, quand une entité change d'état (l'heure fixe devient facultative). Conditions : état d'une entité, valeur numérique, plage horaire, jour ouvré, calendrier libre. Les automatisations personnalisées affichent leurs déclencheurs et conditions en clair.
- **Programmations du robot** dans le Planning, sous celles de Home Assistant : celles enregistrées dans le robot, comme dans l'appli Dreame (elles partent même si Home Assistant est arrêté). Heure, chaque semaine ou une fois, nettoyage complet ou pièces choisies sur la carte, aspiration et eau ; activer, créer, modifier, supprimer. Seule la programmation modifiée change, les autres sont renvoyées telles quelles.
- **Correction — déplacer une forme au doigt** : sur téléphone, une zone, un meuble, un mur virtuel… ne se déplaçait pas en le faisant glisser (le navigateur prenait le geste pour un défilement de la page et l'annulait).

- **Carte & zones en deux sections** repliables, une seule dépliée à la fois, avec une courte explication : « Gestion des zones » (dépliée à l'arrivée, sur Interdites) et « Gestion de la carte » (pièces, cartes, image de fond).
- **Planning repensé** : deux sections repliables, repliées à l'ouverture de l'onglet, avec le nombre de programmations dans le titre et une courte description dessous (le texte de comparaison du haut disparaît). « Plus de réglages » enregistre la programmation puis ouvre son éditeur dans Home Assistant. Une programmation à laquelle des déclencheurs ou conditions ont été ajoutés dans HA reste modifiable dans le Planning : ces ajouts y sont affichés et conservés tels quels. Ouverture et fermeture des sections animées. Programmations du robot : l'eau est proposée même quand son réglage est indisponible (réservoir retiré).
- **Corrections — audit** :
  - Éditeur de carte : une fusion de pièces ou un changement de tapis refait « sans sauvegarde » après un changement d'étage du robot partait sur l'autre étage ; il reste maintenant sur l'étage où il a été fait.
  - Une pièce masquée peut être ré-affichée : liste « Pièces masquées » dans Carte & zones › Pièces.
  - « Prochain nettoyage » de l'Agenda compte aussi les programmations du robot, et les automatisations modifiées dans Home Assistant (d'après leur heure fixe) : il affichait « Aucun » pour elles.
  - « Aller ici » et « Nettoyer autour » demandent avant de remplacer le nettoyage en cours, comme le menu d'appui long ; « Démarrer » ne part plus deux fois sur un double clic.
  - Historique des zones : « Restaurer » demande confirmation et ne propose que les versions de l'étage affiché.
  - Programmations du robot : la liste est relue sur le robot avant chaque modification (sauf dans les 30 s qui suivent la précédente, qu'elle contient déjà) ; une programmation supprimée dans l'appli Dreame ne revient plus.
  - Sauvegarde de carte : une sauvegarde précédente apparue en retard ne peut plus servir de preuve à la nouvelle.
  - Les actions `dreame_control.*` qui modifient la carte ou le robot en profondeur, et `vacuum.send_command`, sont réservées aux administrateurs quand un utilisateur les appelle, directement ou par un script qu'il lance (les automatisations le peuvent toujours).
  - Petites corrections : menu d'appui long fermé au changement d'étage ; avec des modifications non enregistrées, la fenêtre de la tuile demande avant de se fermer et le navigateur avant de quitter la page ; un réglage refusé ne laisse plus d'erreur dans la console ; noms des pièces d'un nettoyage passé tirés de sa propre carte ; la suppression d'une carte compte aussi les programmations du robot sur ses pièces ; noms de carte ou de pièce vides refusés ; une image de fond utilisée par un autre robot est gardée ; une modification interrompue par un rechargement de l'intégration n'envoie rien ; une erreur de préparation de Dreame Control ne bloque plus le robot.

## 1.5.0 — 2026-12-08

- **Présence des programmations expliquée et au choix** : l'éditeur du Planning indique sur quoi se base « maison vide » (par défaut la zone Maison de Home Assistant, c'est-à-dire les personnes à la maison) et ce qui détecte une présence en ce moment. Vous pouvez la baser sur les entités de votre choix : personnes, traceurs, capteurs de présence, d'occupation ou de mouvement (une entité indisponible compte comme une présence). Une condition modifiée dans Home Assistant reste conservée.
- **Fiche Appareil** (Réglages) : modèle, micrologiciel, réseau et signal Wi-Fi, adresse IP, fuseau horaire, langue de la voix.
- **Alertes de la station** dans la carte Entretien : réservoir d'eau propre vide ou absent, réservoir d'eau sale plein, sac à poussière à vérifier, détergent bas (modèles équipés).
- **Historique** : mode de nettoyage (personnalisé, CleanGenius…) et pièces que le robot n'a pas pu atteindre, avec le motif (porte fermée, passage trop bas…), sur les modèles qui le signalent.
- **Télécommande** : aussi au clavier avec Z Q S D (W A S D en QWERTY).
- **Réglages par pièce** : type de serpillière, pour les modèles qui en changent seuls.
- **Correction — réglages rapides du nettoyage** : le type de lavage n'apparaissait jamais sous les commandes (nom erroné) ; le mode CleanGenius y est ajouté. Un test vérifie désormais que chaque réglage lu par l'interface existe dans l'intégration.

## 1.4.0 — 2026-12-08

- **Ordre de nettoyage** : dans Carte & zones › Pièces, « Définir l'ordre » permet de toucher les pièces dans l'ordre voulu, sur la carte ou dans la liste ; les numéros s'affichent sur la carte au fur et à mesure. Les pièces non touchées suivent, dans leur ordre actuel. Envoi par la même commande protégée que les autres réglages de pièces (robot joignable, une modification à la fois, étage vérifié).
- **Historique plus lisible** : nettoyages regroupés par jour (« Aujourd'hui », « Hier », puis la date), bilan des 7 derniers jours (nettoyages, durée, surface), et départs annulés tout de suite (0 min, 0 m²) repliés derrière un bouton.
- **Motif d'arrêt** : chaque nettoyage indique qui l'a lancé et, s'il a été interrompu, qui l'a arrêté (personne, script, automatisation, ou le robot / hors de Home Assistant), les pauses, les erreurs rencontrées (traduites, avec leur explication quand le nettoyage est ouvert) et le motif donné par le robot sur les modèles qui le signalent. Lu dans le journal de bord de Home Assistant (conservé 10 jours par défaut). Quand le robot signale son état après coup, sans l'origine, l'action appelée juste avant sur ce robot est utilisée (administrateurs seulement, comme le veut Home Assistant) ; sinon l'origine est omise plutôt que devinée.
- **Correction — notifications « Nettoyage terminé »** : au départ d'un nettoyage, les téléphones pouvaient recevoir plusieurs fois « Nettoyage terminé : 0 m² en 0 min » (le robot renvoie un moment son état précédent « tâche terminée », pris pour une fin de tâche) ; et la vraie fin était parfois notifiée deux fois. Désormais une seule notification par nettoyage, à sa vraie fin.
- **Nettoyage du code** : retrait de la notification des programmations de la bêta 0.9 et du bandeau « Réenregistrer » des programmations enregistrées par la 1.0.0, ainsi que du code inutilisé. Une programmation par pièces ou zones enregistrée par la 1.0.0 n'est plus signalée : réenregistrez-la une fois depuis le Planning.

## 1.3.0 — 2026-12-07

- **Chargement plus léger** : le fichier chargé sur chaque page de HA passe de 416 à 243 Ko. Seule la langue de l'utilisateur est téléchargée, et les onglets Carte & zones, Planning, Réglages et Historique ne sont chargés qu'à leur première ouverture. Si l'un d'eux ne peut pas être chargé (connexion perdue, ou fichiers remplacés par une mise à jour de l'intégration), l'interface le dit et propose de recharger la page.
- **Chargement plus doux** : une silhouette de plan grisée qui pulse doucement remplace « Chargement de la carte… », et chaque onglet apparaît en léger fondu.
- **Carte native** : passage en fondu enchaîné entre l'image de l'intégration et le dessin de Dreame Control, dans les deux sens.
- **Moins d'animations** : si le système le demande, les animations continues (anneau du robot, pastille de la pièce en cours) sont coupées, comme les autres.
- **Vibration** : un retour haptique bref accompagne l'appui long sur la carte, le choix d'une pièce, les bascules (verrou, 3D, carte native) et le bouton menu. Home Assistant s'en charge (vibration du navigateur ou appli compagnon), selon le réglage « Vibration » du profil.
- **Carte Lovelace** : les boutons flottants de la carte (localiser, verrouiller, 3D, carte native) se rangent dans un bouton menu. Un appui le déplie en cascade, un nouvel appui, un appui sur la carte ou Échap le replie. Une pastille sur le bouton menu signale qu'un réglage est actif (verrou, 3D ou carte native). L'animation est coupée si le système demande moins d'animations. L'en-tête du panneau garde ses boutons.

## 1.2.1 — 2026-12-07

- **Carte native** : le robot avance désormais en douceur au lieu de sauter d'une position à l'autre, et son trajet le suit, comme sur le dessin de Dreame Control. L'intégration dessine l'image sans le robot ni le trajet, avec les mêmes réglages que la caméra de carte (couleurs, icônes, objets masqués). Dreame Control les dessine par-dessus, et l'image n'est renvoyée que lorsqu'elle change. Les notifications et la caméra de carte ne changent pas.

## 1.2.0 — 2026-12-07

- **Carte native** : nouveau bouton sur la carte (panneau et carte Lovelace, choix mémorisé par robot et par appareil). Il affiche l'image dessinée par l'intégration, la même que celle des notifications, au style de l'appli Dreame, à la place du dessin de Dreame Control. La sélection des pièces, les zones, les étiquettes et l'appui long restent disponibles par-dessus. La vue 3D, les aperçus (historique, récupération) et l'édition des zones gardent le dessin de Dreame Control.

## 1.1.0 — 2026-12-07

**Changement important** : Home Assistant **2026.10** minimum (la 1.0.0 annonçait 2025.1, jamais testée) ; HACS ne proposera pas cette version à une installation plus ancienne.

- Dernières corrections :
  - **Membre du foyer non administrateur** : le Planning, l'Agenda et « Lancer maintenant » (avec sa protection contre les pièces d'un autre étage) lisent de nouveau les programmations, par une commande en lecture seule limitée aux automatisations de ce robot (détail des seules programmations Dreame Control simples).
  - **Bascule depuis Dreame Vacuum** : déclencheurs sur les événements `dreame_vacuum_*` de ce robot réécrits en `dreame_control_*` (les autres, et ceux sans filtre d'entité sauf s'il est certain qu'aucun autre robot ne reste sous Dreame Vacuum, listés pour correction à la main) ; entités que vous aviez activées sous Dreame Vacuum réactivées ; « Afficher comme » et catégories repris ; historique plus long de Dreame Vacuum de nouveau utilisé par les statistiques.
  - **Programmations** : une action ou condition « dc: » dupliquée dans l'éditeur de HA rend la programmation « avancée » (elle n'est plus supprimée au prochain enregistrement) ; nom par défaut avec le nom du robot ; liste qui n'est plus écrasée par une réponse ancienne.
  - **Carte** : modifications refusées tant que la carte du robot n'est pas chargée (au démarrage de HA, une restauration pouvait écrire les zones sur un autre étage sans instantané) ; étage revérifié après l'instantané ; murs rattachés à une pièce dessinés comme des murs (relief 3D) ; plus de faux « impossible de dessiner la carte » quand seul le calque de sélection est refusé ; couleur principale du profil et formats de couleur récents pris en compte ; plus de glissement de la carte sous le menu de l'appui long ; confirmation avant que l'appui long remplace une tâche en cours ; carte en direct de nouveau envoyée après un rendu raté.
  - **Accessibilité** : choix des pièces au clavier dans le Planning et l'outil Pièces ; réglages à choix nommés pour les lecteurs d'écran ; cibles des obstacles agrandies.
  - **Assist** : « renvoie-le à la base » (avec ou sans tiret) et « send the vacuum home » reconnus ; seules les pièces de la carte sélectionnée de chaque robot sont inscrites, lues par l'identifiant de la carte (deux cartes de même nom ne se confondent plus).
  - **Serveur** : `maps/action` refuse un identifiant de carte inconnu ou nul. Un non-administrateur n'obtient le détail que des programmations Dreame Control simples (une programmation complétée dans HA, par exemple d'une notification, s'affiche « personnalisée »).
  - **Outillage** : contrôle après mise à jour : lecture refusée (jeton non administrateur) signalée au lieu de « aucun problème », messages de Dreame Vacuum ignorés ; CI : la dernière version de HA est vérifiée réellement installée, actions GitHub en version Node 24, mises à jour de dépendances hebdomadaires (Dependabot, vers la branche dev) ; outils de développement à jour (vitest 5, puppeteer 26 : plus aucune vulnérabilité connue) ; serveur des captures limité à la machine locale.
- Nouvelles corrections :
  - **Bascule depuis Dreame Vacuum** : les actions `dreame_vacuum.*` des automatisations de ce robot sont réécrites en `dreame_control.*` (elles ne pilotaient plus rien après la bascule) ; automatisations « appareil » listées pour correction à la main ; correction des automatisations relançable si l'onglet a été fermé pendant la bascule ; texte d'explication corrigé ; la carte « Automatisations à corriger » peut être ignorée (elle ne revient que pour une automatisation nouvellement concernée).
  - **Utilisateur non administrateur** : plus d'appel à une API réservée aux administrateurs (risque de « tentative de connexion échouée » répétée, voire de bannissement d'IP).
  - **« Reprendre »** : n'est plus proposé (bandeau d'erreur, bouton principal) quand aucune tâche n'est en cours, au lieu de lancer un nettoyage complet.
  - **Carte** : carte blanche sur iPhone après agrandissement détectée et redessinée plus petite ; aperçu réduit enfin affiché ; cartes tournées de 90°/270° dans le même sens que l'image de la caméra ; disposition téléphone sur les anciens Safari ; repli des couleurs sur iOS < 16.2 (toute l'interface) ; erreur d'obstacle affichée dans la bonne fenêtre ; fenêtre de la tuile à jour après la bascule ; étiquettes masquées pendant le passage 2D/3D ; éditeurs de carte qui réessaient si HA ne répond pas.
  - **Serveur** : restauration d'un autre étage qui échoue → étage d'avant resélectionné ; nouveaux instantanés de zones comparés strictement à l'étage, versions sans étage ignorées à l'import ; pièces masquées, type de sol, tapis et choix de la nouvelle carte protégés (verrou, étage, connexion) ; renommages confirmés par le robot ; preuve de sauvegarde plus stricte ; renommer une pièce sans changer son nom ne bloque plus l'éditeur ; Assist ne reconnaît que les pièces connues (« nettoie la vaisselle » n'est plus intercepté) et un nom de pièce avec un caractère spécial (`\`, `;`…) ne casse plus les commandes vocales de HA ; noms de pièces avec tiret ou dans d'autres écritures (thaï, devanagari…) reconnus ; deux pièces de même nom ne sont plus devinées (aucune n'est nettoyée) ; renommer une pièce absente de la carte est refusé tout de suite.
  - **Planning** : « Lancer maintenant » prévient de l'attente d'une maison vide ; import qui ne prend plus une programmation différente pour un doublon ; nom par défaut qui suit l'heure ; automatisation YAML de paquet en lecture seule ; suppression d'une carte : programmations concernées signalées.
  - **Outillage** : contrôle CI avec la dernière version de Home Assistant et exécution hebdomadaire ; captures qui échouent sur carte vide ou mauvais onglet ; contrôle après mise à jour qui lit les traces des programmations ; test de compatibilité appliqué au bundle publié ; texte complet d'Apache-2.0 dans les licences.
- Corrections complémentaires :
  - Tapis : enregistrer un tapis garde l'identifiant (donc le type, les franges et le nettoyage réglés) et la forme ovale de tous les tapis ; les zones ne sont renvoyées au robot que si elles ont changé.
  - Bascule depuis Dreame Vacuum : les programmations Dreame Control qui visaient une entité renommée sont listées puis corrigées ; correspondance des entités par plateforme.
  - Fusion, division et éléments de carte refusés si l'étage change pendant la sauvegarde, et fusion, division et tapis refusés si un nettoyage démarre pendant celle-ci ; restauration sans réponse du robot signalée clairement ; renommer une carte exige un nom (dans l'interface).
  - Import : un robot réinstallé est reconnu ; une automatisation d'un autre robot n'est jamais écrasée ; fichier malformé sans plantage.
  - Carte : obstacle d'un aperçu sans photo ni « Ignorer » erronés ; aperçu trop grand réduit ou abandonné proprement ; choix de robot ignoré quand le sélecteur est désactivé ; cible d'un « aller ici » affichée ; zoom conservé au redimensionnement ; focus rendu à la fermeture des fenêtres.
  - Tapis détectés que vous aviez ignorés : restent ignorés après un enregistrement. Identifiant de robot des sauvegardes propre à votre installation de Home Assistant (une sauvegarde plus ancienne est reconnue par l'appareil ou par son nom).
  - Anciennes programmations 0.9 supprimées avec l'appareil ; avis de licence tiers (Lit, icônes MDI) dans le paquet.
- Fiabilité des modifications de carte et de l'import :
  - Zones « enregistrées » seulement avec l'accusé de réception du robot ; tapis, seuils, meubles et rideaux passés par le serveur (verrou, étage, sauvegarde, refus pendant un nettoyage s'il y a des tapis) ; fusion, division, renommage de pièce et choix de carte refusés pendant un nettoyage ; restauration d'après le fichier de la version (refusée si cette version n'existe plus).
  - Import d'un autre robot : seulement les nettoyages complets ; ancien fichier d'un autre robot reconnu ; doublons évités même si l'identifiant a disparu ; deux programmations importées dans la même milliseconde ne s'écrasent plus.
  - « Attendre que la maison soit vide » ne démarre plus si la présence est inconnue (programmations nouvelles ou réenregistrées ; celles enregistrées avant sont signalées dans le Planning avec un bouton « Réenregistrer ») ; secondes d'une heure réglée dans HA conservées ; Enregistrer désactivé sans heure valide.
  - Bascule : entités sans équivalent listées avant de confirmer. Programmations de la bêta 0.9 (non reprises par la 1.0.0) signalées une fois au démarrage par une notification qui les liste en détail (heure, jours, pièces ou zones, passages, aspiration, présence), pour les recréer.
  - Carte et gestes : voir les corrections de la carte (3D sur carte tournée, photos d'obstacles, canvas refusé sur iPhone, accessibilité de la fenêtre et des onglets).
  - Assist ne réagit plus à « lave… » (« lave la vaisselle »). Licences (projet, amont) incluses dans le paquet installé.
  - Outillage : contrôle CI que le code amont généré correspond au script de synchro ; test de contrat élargi ; contrôle après mise à jour avec certificat vérifié par défaut.
- **Correctifs importants**
  - Programmations par pièces ou zones : elles comparaient le mauvais identifiant de carte (carte en direct au lieu de l'étage) et ne partaient jamais. Une programmation enregistrée avec l'ancien identifiant est signalée dans le Planning, avec un bouton « Réenregistrer » (rien n'est modifié sans votre clic).
  - Fusion et division de pièces : le mauvais identifiant de carte était envoyé au robot (échec probable sur un seul étage).
  - Plusieurs étages : modifier une programmation d'un autre étage ne la rattache plus à l'étage affiché ; « Lancer » refuse une programmation d'un autre étage ; noms de pièces qui ne sont plus mélangés entre étages ; fusion ou division refusée si l'étage a changé pendant l'édition.
  - Sauvegarde du robot avant une modification : un ancien « réussi » n'est plus pris pour le nouveau, une réussite brève n'est plus manquée. La sauvegarde n'est considérée faite que sur une preuve réelle (sinon vous choisissez de continuer sans) ; restauration précédée d'une sauvegarde quel que soit l'étage ; suppression, restauration et cartographie refusées pendant un nettoyage ; confirmations de suppression et de cartographie plus explicites (irréversible, versions de récupération perdues).
  - Import d'une sauvegarde : met à jour sans écraser les modifications faites dans HA, sans doublon, ignore une puissance inconnue du robot.
  - Version d'historique d'un autre étage : message clair. Seuil d'usure modifié pris en compte immédiatement. Appui long sur une carte d'aperçu (récupération, historique) : plus d'action envoyée au robot ; sur la carte Wi-Fi, seule « Le routeur Wi-Fi est ici » reste proposée.
  - La notification « vidage automatique non effectué (Ne pas déranger) » ne revient plus à chaque démarrage de Home Assistant.
- **Carte** : zones en biais affichées avec leur angle (avertissement avant de les enregistrer, le robot ne reçoit que des zones droites) ; tapis ovales ; carte Wi-Fi sans fausses pièces ; pincement qui déplace aussi la carte ; deux doigts fiables en mode coopératif ; mode coopératif correct sur iPad en paysage ; carte qui ne reste plus blanche si l'iPhone refuse un canvas ; animation reprise correctement au retour sur la page.
- **Interface** : modifications non enregistrées signalées aussi en fermant la fenêtre ou en changeant de robot ; Planning en lecture seule pour un non-administrateur ; messages d'erreur lisibles ; unités du capteur respectées ; seuil d'usure réglé utilisé partout (pour un administrateur ; seuil par défaut sinon) ; historique sans « Interrompu » à tort ; sélection des pièces possible au clavier (liste de pièces) ; accessibilité (rôles, libellés, menu au clavier).
- **Serveur** : bascule depuis Dreame Vacuum plus sûre (reprise conservée en cas d'échec partiel, pas de double exécution, alias et exposition à Assist repris, entités désactivées par l'utilisateur seulement) ; panneau latéral retiré quand il n'y a plus d'appareil ; Assist : noms de pièces contenant « et », phrases retirées sans appareil ; notifications distinctes par type ; restes inactifs de la carte payante retirés.
- **Traductions** : assistant de configuration traduit en allemand, espagnol, italien et néerlandais ; allemand au vouvoiement, interface en espagnol au tutoiement ; clés inutilisées retirées.
- **Qualité** : Home Assistant 2026.10 minimum (version testée) ; tests de l'interface (Vitest), test de contrat interface ↔ serveur, analyse statique (ruff), tests sur la version minimale de HA dans le CI, script de vérification complet, contrôle en lecture seule après mise à jour, captures du README en anglais.

## 1.0.0 — 2026-12-06

Première version stable. Tout ce qui suit a été ajouté ou corrigé depuis la bêta 0.9.0.

**Changement important depuis la 0.9.0** : les programmations de la bêta (planificateur interne, événement `dreame_control_schedule`) sont remplacées par de vraies automatisations Home Assistant ; les anciennes ne sont pas reprises automatiquement, il faut les recréer dans le Planning.

Arrivé entre la bêta et la 1.0.0 :

- Après une cartographie, un bandeau demande de garder la nouvelle carte ou de revenir à la précédente (le robot attend ce choix). La confirmation de la cartographie rapide prévient que la nouvelle carte remplace l'actuelle.
- Robot affiché sur sa base quand il y est et que la carte n'a pas de position (ex. après restauration d'une carte). Télécommande : mention que le robot n'envoie pas sa position pendant le pilotage manuel.
- Les programmations sont désormais de vraies automatisations Home Assistant (catégorie et étiquette « Dreame Control ») : visibles dans la liste des automatisations, toutes les options, traces. L'onglet Planning liste toutes les automatisations du robot ; éditeur simple avec présence (annuler / attendre que la maison soit vide) et « ne pas refaire si déjà nettoyé aujourd'hui » ; les automatisations personnalisées s'ouvrent dans l'éditeur de Home Assistant. Le planificateur interne est retiré.
- Assistant de bascule (Réglages) : remplace Dreame Vacuum et donne ses identifiants d'entités et personnalisations à Dreame Control, les automatisations et tableaux de bord continuent de fonctionner.
- Éditeur visuel de la carte Lovelace (robot, présentation, onglets, hauteur) avec variantes compacte et carte seule. Mode Point (aller ici, nettoyer autour). Modes de nettoyage rapides. Pièces avancées (type, masquer, type de sol et sens des lames, ordre sur la carte). Graphique d'activité (semaine / mois). Export / import. Notifications téléphone (fin avec la carte, erreurs avec boutons Reprendre / Base, consommables usés), pièces usées ajoutées à une liste « À faire ». Commandes vocales Assist (FR / EN). Carte de couverture Wi-Fi (modèles compatibles).
- Interface en allemand, espagnol, italien et néerlandais. Édition expérimentale des meubles et rideaux (modèles compatibles). Limites connues dans le README.
- Carte Lovelace : onglets fixes, seul le contenu de l'onglet défile ; hauteur automatique (sans hauteur fixée) : la carte s'agrandit selon son contenu ; un doigt fait défiler la page, deux doigts déplacent / zooment la carte (Ctrl + molette sur PC) ; bouton cadenas ; le bouton de localisation centre sur le robot (nouvel appui : toute la carte). Nouvelle carte tuile (état et boutons) qui ouvre la vue complète dans une fenêtre.
- Nouvelle disposition façon appli pour la page Dreame Control et la fenêtre de la tuile : en-tête d'état (robot avec anneau de batterie, état, prochain et dernier nettoyage, alertes d'entretien), grande carte, contenu de l'onglet dans un panneau qui monte depuis le bas (poignée à glisser ou toucher), barre d'onglets en bas ; cartes Home Assistant séparées, toute la largeur. La carte Lovelace garde sa disposition.
- La page Dreame Control devient une console de contrôle : onglets de pages en haut (Contrôle, Carte & zones, Planning, Réglages, Entretien, Historique) ; sur grand écran, une colonne de cartes (état avec batterie / surface / durée, nettoyage, réglages du nettoyage, agenda, entretien) à côté d'une grande carte avec son en-tête ; sur téléphone, une colonne, la carte d'abord ; Réglages et Entretien en grille de cartes. Remplace la disposition façon appli.

Corrections et ajouts de la 1.0.0 :

- Fonctions de l'appli ajoutées (modèles équipés ; non testées sur le D10 Plus) : type et nettoyage de chaque tapis ; obstacle détecté par erreur à ignorer (ou plus) ; réglages de serpillière par pièce (humidité, trajet, pression, température) ; raccourcis renommés ou supprimés ; nouvelle carte par cartographie complète ; position du routeur sur la carte Wi-Fi ; recherche dans les réglages.
- Compléments :
  - Programmations par pièces ou zones liées à leur carte : sur un autre étage, elles ne partent pas (signalé dans la liste). Sélection du Nettoyage et brouillon de programmation vidés au changement de carte.
  - Carte suspendue quand l'onglet est caché depuis 30 s (tablette murale, écran éteint) : le robot n'est plus interrogé pour rien ; reprise au retour.
  - Historique : la carte d'un nettoyage est retrouvée par sa date exacte (deux nettoyages dans la même minute ne décalent plus l'affichage).
  - Télécommande : ordres envoyés dans l'ordre, arrêt toujours en dernier ; au premier échec elle s'arrête avec un message ; pilotage aux flèches du clavier.
  - Import d'une sauvegarde : les versions de zones du fichier rejoignent l'historique (même robot).
  - Programmations : un délai d'attente enregistré autrement par HA (objet, secondes, 1 h 30) n'est plus écrasé à l'enregistrement.
- Actions (nettoyer des pièces, des zones…) : le choix de l'aspirateur fonctionne de nouveau dans l'éditeur visuel de HA (il cherchait les entités de Dreame Vacuum).
- Corrections :
  - Éditeur et cartes : réservés aux administrateurs (message à la place des outils sinon) ; édition abandonnée si la carte change, zones envoyées avec la carte attendue ; sauvegarde avant restauration (modèles compatibles) ; confirmation avant vidange, vidage du réservoir, auto-réparation de la base et sauvegarde de carte ; avertissement avant de quitter un onglet avec des modifications non enregistrées.
  - Carte : pièces masquées ni dessinées ni cliquables, cadrage sans elles ; trajets avec serpillière reconnus comme nettoyage ; sélection dans un calque séparé et trajet mémorisé (gestes plus fluides) ; la vue ne dérive plus quand la carte s'agrandit, et revient à l'ensemble au changement d'étage ; murs 3D plus coupés aux bords ; gestes corrigés (double-clic, stylet, trois doigts, geste interrompu sur une forme, suppression d'une forme au clic).
  - Nettoyage : « Reprendre » seulement en pause ou en erreur, et reprend vraiment en erreur ; progression sans pourcentage pour un nettoyage localisé ou un « aller ici ».
  - Planning : état activé à jour, carte Agenda rafraîchie après un enregistrement, chargement plus rapide ; import de sauvegarde vérifié (liste affichée avant confirmation, programmations reconstruites pour le robot, zones d'un autre robot ou d'une autre carte refusées).
  - Assist : pièces de la carte sélectionnée seulement ; réponses claires (aucun robot, plusieurs aspirateurs, échec).
  - Notifications : pas d'alerte pour une erreur déjà présente au démarrage ni au retour d'une indisponibilité.
  - Divers : bascule depuis Dreame Vacuum reprenable si HA s'arrête au milieu ; robots pas encore chargés écartés, carte rechargée après un rechargement de l'appareil ; « Chargement » au lieu de « Aucun appareil » ; dates dans le fuseau du profil HA ; unités des durées respectées ; pop-up libéré à la fermeture, adapté à l'encoche de l'iPhone, Échap sans effet sous une boîte de dialogue HA ; accessibilité (clavier sur la tuile, rôles, libellés).
- Modifications de carte plus sûres : refus clair si le robot est hors ligne, une seule modification à la fois (double clic, deux onglets), commande refusée par le robot signalée au lieu d'être annoncée réussie, sauvegarde avant fusion / division attendue jusqu'à son vrai succès.
- Progression du nettoyage en cours : barre d'avancement et surface restante (carte d'état), pièces terminées cochées, pièce en cours mise en avant sur la carte, pièces hors de la tâche atténuées.
- Appui long (ou clic droit) sur la carte : nettoyer cette pièce, l'ajouter à la sélection, ouvrir ses réglages, aller à ce point, nettoyer autour.
- Carte 3D plus lisible (pieds de meubles en points discrets, ombre au pied des murs, épaisseur du plancher) ; sélecteur de robot dans la carte complète et dans la tuile.
- Carte : couleurs pastel douces (thèmes clair et sombre), trajet lissé et plus marqué vers la fin, surface déjà nettoyée affichée en clair.
- Vue 3D (bouton 2D / 3D, mémorisé par robot) : carte inclinée en perspective, murs en relief, noms des pièces toujours droits ; gestes et édition fonctionnent aussi en 3D.
- Boutons de commande selon l'état du robot (tuile, carte Lovelace, page) : Arrêter grisé sans tâche en cours, Base masqué à la station et grisé pendant le retour, Pause pendant un retour, tout grisé si le robot est indisponible. Tuile : pièce en cours et surface pendant le nettoyage, ⚡ en charge, pas de double appui.
- Audit : nombreuses corrections (changement de robot, reconnexion de la carte après un redémarrage de HA, notifications de fin de nettoyage, sauvegarde avant fusion / division, programmations modifiées dans HA conservées, fuseau horaire, mémoire).

## 0.9.0 (bêta) — 2026-12-06

Première bêta publique.

- Première bêta : intégration autonome (backend Tasshack v2.0.3, sans la carte
  payante), import depuis Dreame Vacuum, panneau latéral et carte Lovelace avec
  carte en direct, nettoyage complet / par pièce et commandes de base.
- Nettoyage par zone comme dans l'appli : jusqu'à 5 zones, déplacées et redimensionnées sur la carte, 1 à 3 passages (aussi pour les pièces). Commandes en colonne latérale sur grand écran.
- Déplacement fluide du robot : interpolé entre deux positions à la cadence mesurée, le tracé suit le robot.
- Éditeur de carte : zones interdites, zones sans serpillière, murs virtuels (ajout, déplacement, redimensionnement, suppression, enregistrement) ; chaque enregistrement garde la version précédente dans Home Assistant, restaurable depuis l'historique.
- Pièces : renommer, diviser (ligne pointillée), fusionner deux pièces ; sauvegarde de la carte par le robot d'abord quand il le permet.
- Programmations exécutées par Home Assistant : heure, jours ou une seule fois, complet / pièces / zones, passages, aspiration, « seulement si personne n'est à la maison » ; lancement immédiat, activation / désactivation. Événement `dreame_control_schedule` après chaque exécution (retiré en 1.0.0).
- Interface en onglets : Nettoyage, Carte, Programmes. Bundle servi en no-cache (mises à jour sans vider le cache du navigateur).
- Tests automatiques (parcours de configuration, programmations, historique) en CI.
- Onglet Réglages (groupés, s'adapte à chaque modèle), onglet Entretien (consommables avec usure et remise à zéro, statistiques), onglet Historique (chaque nettoyage avec sa carte et son trajet sur la carte principale).
- Réglages par pièce (aspiration / passages personnalisés, ordre de nettoyage) et choix de l'étage pour les cartes multi-étages, dans Carte → Pièces.
- Gestion des cartes (versions de récupération avec aperçu et restauration, renommer, supprimer, choisir, cartographie rapide), télécommande, raccourcis, tapis / seuils / meubles / obstacles IA avec photo (modèles compatibles). Rendu lissé de la carte (contours arrondis, diagonales nettes), redessiné seulement quand la carte change vraiment.
- Erreurs et avertissements : bandeau sur la carte avec l'explication traduite, l'illustration de la solution et des actions (reprendre, retour base, effacer l'avertissement). Icône de l'intégration (brand).
