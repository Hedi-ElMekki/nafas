# Guide du projet Nafas — tout comprendre pour la soutenance

Ce document explique **comment Nafas fonctionne**, fonction par fonction, et **où se trouve chaque chose dans le code**.
Il est écrit pour Hedi et Maram : à lire avant la soutenance, pour pouvoir expliquer chaque choix au jury.

Sommaire
1. [Nafas en une minute](#1-nafas-en-une-minute)
2. [Django en 10 notions](#2-django-en-10-notions-le-vocabulaire-à-maîtriser)
3. [Le trajet d'une requête](#3-le-trajet-dune-requête-de-bout-en-bout)
4. [Organisation des dossiers](#4-organisation-des-dossiers)
5. [Fonction 1 — Comptes, rôles, connexion](#5-fonction-1--comptes-rôles-connexion)
6. [Fonction 2 — Rendez-vous](#6-fonction-2--rendez-vous)
7. [Fonction 3 — Planning](#7-fonction-3--planning-cours-examens-créneaux-libres)
8. [Fonction 4 — Galet, le chatbot](#8-fonction-4--galet-le-chatbot)
9. [Sécurité et données sensibles](#9-sécurité-et-protection-des-données)
10. [Interface, UX et identité visuelle](#10-interface-ux-et-identité-visuelle)
11. [Tests et Git](#11-tests-automatiques-et-git)
12. [Antisèche : « où est le code de… ? »](#12-antisèche--où-est-le-code-de-)

---

## 1. Nafas en une minute

**Le problème** : face au stress (examens, charge de travail), les étudiants hésitent à consulter le psychiatre de l'institut
(démarche, peur d'avoir à se justifier) et n'ont aucune aide au quotidien. Les conseils d'organisation sont génériques.

**La solution** : une application web qui réunit trois services liés entre eux.

| Service | Ce que ça fait | Le lien avec les autres |
|---|---|---|
| **Rendez-vous** | Réserver un créneau le mardi, **sans motif** | Galet propose le bouton « Prendre rendez-vous » |
| **Galet** (chatbot) | Écoute, conseils, respiration, protocole de crise | Lit le planning pour des conseils concrets |
| **Planning** | Cours + examens, grille avec créneaux libres | Alimente Galet en créneaux réels |

**Trois rôles** : étudiant (inscription libre), psychiatre (créé par l'admin), administrateur (interface Django).

---

## 2. Django en 10 notions (le vocabulaire à maîtriser)

| Notion | Définition simple | Exemple dans Nafas |
|---|---|---|
| **Framework full-stack** | Boîte à outils qui gère le serveur, la base de données ET les pages | Django gère tout Nafas |
| **MVT** (Modèle-Vue-Template) | Architecture de Django. **Modèle** = données, **Vue** = logique, **Template** = page HTML | `rendezvous/models.py`, `views.py`, `templates/` |
| **Modèle / ORM** | Une classe Python = une table SQL. L'ORM écrit le SQL à notre place (protège des injections SQL) | `class Creneau(models.Model)` → table `rendezvous_creneau` |
| **Migration** | Fichier qui décrit une modification de la base. `migrate` l'applique | `rendezvous/migrations/0002_note_privee.py` |
| **Vue** | Fonction qui reçoit une requête HTTP et renvoie une réponse | `def index(request)` dans `rendezvous/views.py` |
| **URL / route** | Associe une adresse à une vue | `path("planning/", ...)` dans `config/urls.py` |
| **Template** | Page HTML avec des variables `{{ }}` et des balises `{% %}`. Échappe le HTML automatiquement (anti-XSS) | `templates/base.html` étendu par toutes les pages |
| **Formulaire** (`forms.py`) | Décrit les champs ET leur validation côté serveur | `CoursForm.clean()` refuse les chevauchements |
| **Middleware** | Couche traversée par chaque requête (sécurité, session, CSRF…) | liste `MIDDLEWARE` dans `config/settings.py` |
| **Admin** | Interface de gestion générée automatiquement depuis les modèles | `/admin/`, configurée dans `*/admin.py` |

Autres termes utiles :
- **Décorateur** (`@role_requis("etudiant")`) : une « enveloppe » placée au-dessus d'une vue pour la protéger.
- **Context processor** : fonction qui ajoute des variables à toutes les pages (le menu selon le rôle).
- **Commande de gestion** : `python manage.py charger_demo`, notre script de données de démo.
- **HTMX** : petite bibliothèque JavaScript : un clic envoie une requête et remplace un morceau de page, **sans recharger** (le chat).
- **CSRF** : attaque où un autre site fait envoyer un formulaire à l'insu de l'utilisateur ; Django l'empêche par un jeton secret dans chaque formulaire.

---

## 3. Le trajet d'une requête, de bout en bout

Exemple : l'étudiante clique sur « Demander ce créneau ».

```
Navigateur ──POST /rendez-vous/ (créneau=42, jeton CSRF)──►
  1. Middlewares (config/settings.py → MIDDLEWARE)
       SecurityMiddleware : en-têtes de sécurité
       SessionMiddleware + AuthenticationMiddleware : qui est connecté ? → request.user
       CsrfViewMiddleware : le jeton CSRF est-il valide ? sinon page « La page a expiré »
  2. Routage : config/urls.py → "rendez-vous/" → rendezvous/urls.py → "" → views.index
  3. Décorateur @role_requis("etudiant") (comptes/decorateurs.py)
       pas connecté → redirection vers /connexion/ ; mauvais rôle → 403
  4. Vue rendezvous/views.py → index()
       DemandeForm (forms.py) vérifie que le créneau 42 est VRAIMENT disponible
  5. Service rendezvous/services.py → demander()
       règles : un seul RDV à venir, créneau futur et non bloqué
       création en base (contrainte d'unicité = pas de double réservation)
       notification au psychiatre
  6. Message de succès + redirection → la page se réaffiche avec « En attente de confirmation »
◄── HTML généré par le template rendezvous/templates/rendezvous/etudiant.html
```

**Pourquoi des « services » ?** Les règles métier (qui a le droit de faire quoi, quand) sont dans `services.py`, pas dans les vues.
Avantages : faciles à tester, et une vue ne peut pas les contourner.

---

## 4. Organisation des dossiers

```
nafas/
├── manage.py                 point d'entrée des commandes Django
├── config/
│   ├── settings.py           réglages : apps, base, sécurité, langues, IA… (lit .env)
│   └── urls.py               routes principales → inclut celles de chaque app
├── comptes/                  APP 1 : utilisateurs
│   ├── models.py             Utilisateur (rôle, consentement)
│   ├── forms.py              inscription, connexion (+ blocage), suppression de compte
│   ├── views.py              accueil, inscription, connexion, tableaux de bord, compte
│   ├── decorateurs.py        @role_requis : contrôle d'accès par rôle
│   ├── chiffrement.py        ChampChiffre : chiffrement Fernet transparent
│   ├── limitation.py         compteur d'échecs de connexion
│   ├── context_processors.py menu selon le rôle, bandeau de démo
│   └── management/commands/charger_demo.py   données de démonstration
├── rendezvous/               APP 2 : créneaux, RDV, notes, notifications
│   ├── models.py  services.py  views.py  forms.py  urls.py
├── planning/                 APP 3 : cours, examens
│   ├── models.py  services.py (créneaux libres)  views.py  forms.py  donnees_demo.py
├── chatbot/                  APP 4 : Galet
│   ├── moteur.py             chef d'orchestre : crise → IA → règles
│   ├── crise.py              détection de détresse
│   ├── ia.py                 appel Groq / Gemini
│   ├── regles.py             moteur à règles hors ligne
│   └── config_crise.py       numéros d'urgence (seul fichier à modifier)
├── templates/                base.html, includes (champ de formulaire), pages d'erreur
├── static/                   nafas/css (tokens + styles), nafas/js, vendor (Bootstrap, HTMX)
├── branding/                 logo, charte PDF, affiches, tokens.css
└── docs/                     ce guide, UX.md, schémas, captures, questions du jury
```

Chaque **app** a la même structure : `models.py` → `forms.py` → `services.py` → `views.py` → `urls.py` → `templates/`.

---

## 5. Fonction 1 — Comptes, rôles, connexion

### Ce que voit l'utilisateur
Accueil public → « Créer mon compte » (prénom, nom, e-mail, mot de passe, case de consentement) → tableau de bord.

### Comment ça marche
| Étape | Fichier | Explication |
|---|---|---|
| Modèle | `comptes/models.py` | `Utilisateur` hérite d'`AbstractUser` (Django fournit mot de passe haché, nom, e-mail). On ajoute `role` et `consentement_le`. Déclaré dans `settings.AUTH_USER_MODEL`. |
| Inscription | `comptes/forms.py → InscriptionForm` | Vérifie : champs remplis, e-mail unique (insensible à la casse), mot de passe solide (règles de `settings.AUTH_PASSWORD_VALIDATORS`), consentement coché. `save()` **impose** le rôle étudiant et **hache** le mot de passe (PBKDF2). |
| Connexion | `ConnexionForm` | L'e-mail sert d'identifiant. Après 5 échecs → blocage 15 min (`limitation.py`), avec avertissement avant. |
| Rôles | `comptes/decorateurs.py` | `@role_requis("psychiatre")` : non connecté → page de connexion ; mauvais rôle → erreur 403. |
| Menu | `context_processors.py` | Le menu change selon le rôle (4 onglets étudiant, 3 psychiatre). |
| Tableau de bord | `views.tableau_de_bord` | Une seule adresse, deux pages selon le rôle. |
| Mon compte | `views.compte`, `supprimer_compte` | Effacer sa conversation ; supprimer son compte en retapant e-mail + mot de passe. Tout est supprimé « en cascade » (`on_delete=CASCADE`). |

**Phrase pour le jury** : « On ne stocke jamais un mot de passe : Django en garde une empreinte PBKDF2 salée. Même nous ne pouvons pas le relire. »

---

## 6. Fonction 2 — Rendez-vous

### Le cycle de vie (schéma `docs/schemas/cycle_rdv.png`)
```
en_attente ──(psy confirme)──► confirme ──(avant l'heure)──► annule
     │──(psy refuse)──► refuse            (créneau de nouveau libre)
     └──(étudiant ou psy annule)──► annule
```

### Côté psychiatre
- **Ouvrir les créneaux** : `services.generer_creneaux()` crée les mardis de 8 h à 14 h par tranches de 30 min, sur 8 semaines
  (12 créneaux par mardi). `get_or_create` → relancer ne crée pas de doublons.
- **Bloquer** une heure (`basculer_blocage`) ou **une journée** (`bloquer_journee`). Les RDV déjà pris ne sont **pas** annulés en silence :
  le psychiatre est averti et décide.
- **Confirmer / refuser / annuler** (`confirmer`, `refuser`, `annuler`) → notification à l'étudiant.
- **Notes privées** (`note`, `enregistrer_note`) : uniquement sur un RDV confirmé, **chiffrées** en base.

### Côté étudiant
- Les créneaux disponibles = futurs, non bloqués, sans RDV actif (`creneaux_disponibles()`).
- Il choisit une heure (boutons radio) puis « Demander ce créneau ».
- **Règles garanties** : un seul RDV à venir à la fois ; impossible de demander un créneau passé ou bloqué.
- **Double réservation impossible** : contrainte `UniqueConstraint` dans `models.py` → même si deux étudiants cliquent
  à la même milliseconde, la base de données refuse le second.
- **Aucun motif demandé** : choix volontaire (moins de freins, moins de données sensibles).

### Notifications
Modèle `Notification` : créé à chaque changement ; pastille rouge sur « Rendez-vous » (compte des non lues) ;
affichées dans « Nouveautés » puis marquées comme lues.

---

## 7. Fonction 3 — Planning (cours, examens, créneaux libres)

- **CRUD complet** : ajouter, voir, modifier, supprimer cours et examens (`planning/views.py`).
  C'est la démonstration du critère « base de données manipulée en CRUD ».
- **Validations serveur** (`planning/forms.py`) : fin après début ; entre 7 h et 21 h ; **pas de chevauchement**
  avec un autre cours ; examen pas dans le passé.
- **Créneaux libres** (`planning/services.py → creneaux_libres`) : pour chaque jour, on trie les cours et on cherche
  les « trous » d'au moins 45 min entre 8 h et 18 h. Algorithme simple : un curseur avance de cours en cours.
- **Grille** (`views.construire_grille`) : chaque cours devient un bloc CSS Grid (ligne = quart d'heure, colonne = jour).
  Sur mobile, la grille devient une liste par jour (6 colonnes illisibles sur un téléphone).
- **Données de démo** : `planning/donnees_demo.py` = notre vrai emploi du temps GBM2 (sans noms d'enseignants).

---

## 8. Fonction 4 — Galet, le chatbot

### Le principe : 3 étages (schéma `docs/schemas/chatbot.png`)
```
message ──► 1. CRISE ? (règles)  ── oui ──► message fixe + numéros d'urgence (AUCUNE IA)
                │ non
                ▼
            2. IA : Groq (gpt-oss-120b) ── échec ──► Gemini (flash-lite)
                │ échec des deux (hors ligne, quota, délai > 15 s)
                ▼
            3. MOTEUR À RÈGLES (toujours disponible)
```
Code : `chatbot/moteur.py → traiter()`.

### 1. Détection de crise (`chatbot/crise.py`)
- Liste d'expressions en **français, anglais, derja (lettres latines) et arabe** (« envie d'en finir », « nheb nmout », « نحب نموت »…).
- Le texte est **normalisé** (minuscules, sans accents ni hamza) pour reconnaître les variantes.
- Faite **avant** l'IA : prévisible, testable, fonctionne hors ligne. On préfère un faux positif à une détresse manquée.
- Affiche les 5 numéros (`config_crise.py`), cliquables (`tel:`), et le bouton « Prendre rendez-vous ». Pas de mascotte : ce moment demande de la clarté.

### 2. IA (`chatbot/ia.py`)
- Groq et Gemini acceptent le **format de l'API OpenAI** → un seul code, le fournisseur se choisit dans `.env`.
- **La consigne** (`CONSIGNE`) fixe le comportement : pas de diagnostic ni de médicament, tutoiement, 80 mots max,
  langue de l'étudiant, uniquement les créneaux réels du planning. Si une consultation est conseillée, l'IA ajoute
  le marqueur `[RDV]` → on le retire et on met en avant le bouton.
- **Données envoyées** : date, planning (matières, horaires), 10 derniers messages. **Jamais le nom ni l'e-mail** (vérifié par un test).

### 3. Moteur à règles (`chatbot/regles.py`)
- Reconnaît une **intention** par mots-clés (examens, sommeil, stress, organisation, tristesse, RDV…).
- Construit la réponse avec le **vrai planning** : « Ton examen de Développement Web est dans 6 jours. Tu as des créneaux libres avant : … ».
- Honnête quand il ne comprend pas, et propose des pistes.

### Interface (HTMX)
Le formulaire a `hx-post` : le message part en arrière-plan, le serveur renvoie **seulement les deux nouvelles bulles**
(`_echange.html`), ajoutées en bas du fil. Pendant l'attente : « Galet réfléchit… ». Sans JavaScript, le même formulaire
marche en envoi classique.

### Historique
Chaque message est enregistré **chiffré** (`MessageChat.contenu = ChampChiffre`). L'étudiant peut tout effacer.
Le psychiatre et l'admin n'y ont pas accès.

---

## 9. Sécurité et protection des données

| Menace | Protection | Où |
|---|---|---|
| Vol de mots de passe | Hachage PBKDF2 + règles de complexité | Django + `settings.AUTH_PASSWORD_VALIDATORS` |
| Devinette de mot de passe (force brute) | Blocage 15 min après 5 échecs | `comptes/limitation.py` |
| Accès à une page interdite | `@role_requis` + filtrage `etudiant=request.user` (404 sur les données d'un autre) | `decorateurs.py`, toutes les vues |
| Saisies malveillantes | Validation **côté serveur** de chaque formulaire | `forms.py` de chaque app |
| Injection SQL | ORM Django (requêtes paramétrées), aucun SQL écrit à la main | modèles |
| XSS (script injecté) | Échappement automatique des templates (`<script>` → `&lt;script&gt;`) | templates, testé |
| CSRF | Jeton dans chaque formulaire et requête HTMX | `{% csrf_token %}`, `hx-headers` |
| Fuite de la base de données | Messages du chat et notes **chiffrés** (Fernet = AES-128 + HMAC) | `comptes/chiffrement.py` |
| Secrets dans le code | Tout dans `.env`, exclu de Git ; `.env.example` sans valeurs | `.gitignore`, `settings.py` |
| Clickjacking, sniffing | `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` | `settings.py` |
| Interception réseau (en ligne) | HTTPS forcé, HSTS, cookies `Secure` + `HttpOnly` | `settings.py` (si `DJANGO_HTTPS`) |
| PC partagé | Session de 2 h, expirée à la fermeture du navigateur | `settings.py` |
| Données envoyées à l'IA | Ni nom ni e-mail ; avertissement « n'écris pas d'infos personnelles » | `chatbot/ia.py` |

**Principes RGPD appliqués** : minimisation (aucun motif de RDV), consentement daté, droit à l'effacement
(conversation, compte), transparence (page Confidentialité). En Tunisie : loi organique n° 2004-63 (INPDP) — *à vérifier avant de la citer*.

**Audit automatique** (`comptes/tests_securite.py`) : un test parcourt **toutes les routes** et vérifie qu'aucune page privée
n'est accessible sans connexion ou avec le mauvais rôle. Si on ajoute une page en oubliant la protection, le test échoue.

---

## 10. Interface, UX et identité visuelle

- **Identité** (`branding/`) : nom Nafas (« souffle »), symbole « ن » (initiale de نفس, une personne qui inspire bras ouverts,
  un sourire), mascotte **Galet** (un galet poli = calme, stabilité), palette Forêt / Sauge / Menthe / Lin, police Readex Pro
  (latin + arabe, incluse dans le projet). Signature : « Respire. Parle. Avance. »
- **Design tokens** : `static/nafas/css/tokens.css` = une seule source pour couleurs, police, rayons.
- **Règles UX** (`docs/UX.md`, d'après Nielsen Norman Group) : navigation visible (pas de menu hamburger sur ordinateur),
  barre d'onglets mobile ≤ 4 entrées, libellés au-dessus des champs, erreurs à côté du champ avec icône, confirmations précises
  (« Annuler le rendez-vous » / « Garder le rendez-vous »), états vides qui proposent une action, zones tactiles ≥ 44 px,
  contrastes AA vérifiés.
- **Responsive** : Bootstrap 5 (grille) + règles mobiles dédiées (planning en liste, suggestions défilantes).

---

## 11. Tests automatiques et Git

- `python manage.py test` → **84 tests** (règles métier, sécurité, chatbot avec IA simulée, données de démo).
- Un test = un scénario : « un étudiant ne peut pas voir le RDV d'un autre », « une crise n'appelle jamais l'IA »…
- **Git** : un commit par étape fonctionnelle, messages explicites (`feat(chatbot): …`), dépôt GitHub privé.
  `git log --oneline` montre l'avancement étape par étape.

---

## 12. Antisèche : « où est le code de… ? »

| Question du jury | Fichier | Fonction / classe |
|---|---|---|
| Le modèle utilisateur | `comptes/models.py` | `Utilisateur` |
| La protection par rôle | `comptes/decorateurs.py` | `role_requis` |
| Le chiffrement | `comptes/chiffrement.py` | `ChampChiffre` |
| Le blocage après échecs | `comptes/limitation.py` + `forms.py` | `ConnexionForm.clean` |
| La génération des créneaux | `rendezvous/services.py` | `generer_creneaux` |
| L'anti double réservation | `rendezvous/models.py` | `UniqueConstraint "un_seul_rdv_actif_par_creneau"` |
| Le blocage d'une journée | `rendezvous/services.py` | `bloquer_journee` |
| Le calcul des créneaux libres | `planning/services.py` | `creneaux_libres` |
| Le refus des chevauchements | `planning/forms.py` | `CoursForm.clean` |
| Le circuit du chatbot | `chatbot/moteur.py` | `traiter` |
| La détection de crise | `chatbot/crise.py` | `detecter`, `EXPRESSIONS` |
| Les numéros d'urgence | `chatbot/config_crise.py` | `NUMEROS_URGENCE` |
| L'appel à l'IA et la consigne | `chatbot/ia.py` | `repondre`, `CONSIGNE` |
| Le moteur hors ligne | `chatbot/regles.py` | `repondre`, `INTENTIONS` |
| Les réglages de sécurité | `config/settings.py` | section « Sécurité en ligne » |
| Le gabarit commun | `templates/base.html` | menu, bandeau, messages |
| Un champ de formulaire accessible | `templates/includes/champ.html` | — |
| Les données de démo | `comptes/management/commands/charger_demo.py` | `Command.handle` |
| L'audit des routes | `comptes/tests_securite.py` | `AuditDesRoutesTests` |
