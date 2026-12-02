# Règles UX/UI de Nafas

Règles tirées des articles de Nielsen Norman Group (nngroup.com/articles), traduites en décisions
concrètes pour Nafas. Chaque règle cite sa source. Identité visuelle : voir `branding/`.

## 1. Navigation

| Règle | Application dans Nafas | Source |
|---|---|---|
| Sur ordinateur, ne pas cacher la navigation (menu hamburger : découvrabilité −20 % et plus) | Liens principaux toujours visibles dans l'en-tête | Hamburger Menus |
| Sur mobile, 4 à 5 entrées au plus dans une barre d'onglets persistante | Étudiant : barre du bas à 4 onglets (Accueil, Parler, Rendez-vous, Planning). Psychiatre : 3 onglets | Mobile Navigation Patterns |
| Toujours un libellé texte à côté des icônes | Aucune icône seule, ni dans la navigation ni dans les boutons | Icon Usability |
| Montrer clairement où l'on est, sans griser l'onglet actif | Onglet actif en couleur Forêt, avec une marque visible | Low Contrast |
| Respecter les conventions (loi de Jakob) | Logo en haut à gauche, qui ramène à l'accueil ; compte en haut à droite | 10 Heuristics (#4) |

## 2. Formulaires

| Règle | Application | Source |
|---|---|---|
| Le moins de champs possible | Inscription : prénom, nom, e-mail, mot de passe et consentement. Aucun motif de RDV | Web Form Design |
| Libellés au-dessus des champs, sur une seule colonne | Partout | Web Form Design |
| Pas de placeholder à la place d'un libellé | Libellés et aides toujours visibles, hors du champ | Placeholders Are Harmful |
| Marquer chaque champ obligatoire d'un astérisque rouge placé avant le libellé, annoncé aux lecteurs d'écran | `*` et `aria-required`. Exception : le formulaire de connexion | Required Fields |
| Annoncer les règles de format à l'avance | Règles du mot de passe affichées sous le champ dès le départ | Web Form Design, Password Creation |
| Mot de passe masqué sur ordinateur, avec une case « Afficher » | Case « Afficher le mot de passe » | Password Creation |
| Pas de bouton « Effacer » ; « Annuler » nettement moins visible que « Valider » | Un seul bouton principal par formulaire | Web Form Design |
| Erreur à côté du champ : texte, icône, bordure (jamais la couleur seule) ; conserver la saisie | Erreurs Django affichées sous chaque champ et saisie conservée, plus un récapitulatif en haut avec des liens vers les champs | Errors in Forms, Error Messages |
| Ne pas afficher d'erreur avant la fin de la saisie | Validation à l'envoi (serveur), pas pendant la frappe | Errors in Forms |
| Messages d'erreur clairs, constructifs, sans « invalide », sans code, sans humour | « Indique une heure de fin après l'heure de début. » | Error Messages |
| Dates : sélecteur pour les dates proches et saisie libre possible, dates illogiques bloquées | `<input type="date">` natif, examens dans le futur, heure de fin après l'heure de début | Date Input |
| Les boutons ont 5 états : normal, survol, focus visible, appuyé, désactivé | Contour de focus visible partout, désactivé avec `aria-disabled` | Button States |
| Libellés d'action précis, pas « Continuer » | « Créer mon compte », « Demander ce créneau » | Button States |

## 3. Retours et état du système

| Règle | Application | Source |
|---|---|---|
| Moins de 0,1 s : instantané ; au-delà de 1 s : indiquer l'attente ; au-delà de 10 s : indiquer la progression et permettre d'interrompre | Le chat affiche « Galet réfléchit… » avec un indicateur animé ; l'appel à l'IA est coupé à 15 s, puis le repli prend le relais | Response Times, Progress Indicators |
| Retour immédiat après chaque action | Le bouton passe en état de chargement dès le clic (spinner à gauche du libellé) | Visibility of System Status |
| Pas de toast pour une erreur, car il disparaît | Messages en bandeau persistant, que l'utilisateur ferme lui-même | Indicators, Validations, Notifications |
| Signaler un changement d'état externe | « Ce créneau vient d'être réservé par quelqu'un d'autre. » | Visibility of System Status |
| Notifications passives : badge et liste | Badge sur « Rendez-vous » et liste sur le tableau de bord | Indicators, Validations, Notifications |
| Jamais « Aucun résultat » pendant le chargement | Indicateur de chargement d'abord, état vide ensuite | Empty States |

## 4. États vides

Chaque liste vide explique ce qu'elle contiendra et propose l'action pour la remplir.
Par exemple : « Aucun cours pour l'instant. Ajoute ton premier cours pour que Galet t'aide à organiser ta semaine. » suivi du bouton [Ajouter un cours]. Source : *Empty States*.

## 5. Dialogues de confirmation

- Seulement pour les actions graves ou irréversibles : annuler un RDV, effacer l'historique du chat, supprimer son compte.
- Le texte est précis, et les boutons sont nommés par l'action :
  - « Annuler le RDV du mardi 8 déc. à 9 h 30 ? » ;
  - boutons [Annuler le rendez-vous] et [Garder le rendez-vous] ;
  - jamais « Oui » ou « Non ».
- Aucun bouton n'est sélectionné par défaut. Pour la suppression du compte, il faut une étape supplémentaire : retaper son e-mail.
- Sources : *Confirmation Dialogs*, *Modal vs Nonmodal*.

## 6. Chatbot

| Règle | Application | Source |
|---|---|---|
| Dire clairement qu'il s'agit d'un robot et ce qu'il sait faire | En-tête : « Galet est un assistant automatique. Il ne remplace pas un professionnel. » | Chatbots |
| Proposer à la fois des boutons et du texte libre | Suggestions (« Mes examens approchent », « Je dors mal »…) et zone de saisie | Chatbots |
| Ne jamais laisser l'utilisateur dans une impasse ; toujours une issue vers un humain | Bouton « Prendre rendez-vous » toujours visible | Chatbots |
| Avouer quand il ne comprend pas | Le moteur à règles répond « Je ne suis pas sûr de comprendre… » et propose des pistes | Chatbots |
| Méfiance des utilisateurs envers les données sensibles | Rappel : « N'écris pas ton nom ni d'informations personnelles » | Chatbots |
| La crise ne doit pas bloquer l'utilisateur | Protocole de crise affiché dans la conversation, sans fenêtre bloquante, avec les numéros cliquables (`tel:`) | Modal vs Nonmodal |

## 7. Mobile, lisibilité, contraste

- Zones tactiles d'au moins 1 cm × 1 cm, soit au moins 44 px dans Nafas. Les créneaux et les cases de la grille sont espacés. Source : *Touch Target Size*.
- Contraste texte/fond conforme à WCAG AA (≥ 4,5:1), vérifié pour toutes les paires de la charte. Pas de gris sur gris. Source : *Low Contrast*.
- Texte facile à parcourir : la conclusion d'abord, des intertitres explicites, un paragraphe par idée, deux fois moins de mots. Pas de jargon marketing. Source : *How Users Read on the Web*.
- Pas de décoration qui concurrence l'information (design minimaliste). Source : *10 Heuristics* (#8).

## 8. Erreurs fréquentes à ne pas commettre

1. Cacher la navigation derrière un menu hamburger sur ordinateur.
2. Utiliser une icône sans libellé.
3. Utiliser un placeholder à la place d'un libellé.
4. Afficher une erreur uniquement en rouge, loin du champ, ou dans un toast qui disparaît.
5. Afficher une erreur avant que l'utilisateur ait fini de saisir.
6. Écrire « Une erreur est survenue », sans dire quoi faire.
7. Demander « Êtes-vous sûr ? » avec des boutons Oui/Non.
8. Mettre une fenêtre de confirmation sur une action banale.
9. Désactiver un bouton sans expliquer pourquoi.
10. Afficher « Aucun résultat » pendant le chargement, ou un écran vide sans action proposée.
11. Ne donner aucun retour après un clic, ce qui pousse l'utilisateur à recliquer.
12. Laisser le chatbot dans une impasse, sans issue vers un humain.
13. Utiliser des zones tactiles plus petites que 1 cm sur mobile.
