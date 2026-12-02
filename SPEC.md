# SPEC — Nafas (نفس, « souffle »)

Plateforme web de santé mentale pour les étudiants de l'ISTMT.
Mini-projet Développement Web — CI-GBM2TIS — binôme **Hedi El Mekki** et **Maram Mansri**.
Soutenance finale unique (Modalité 2) : **vendredi 04/12/2026**. Livrables : au plus tard le 11/12/2026.

> Statut : **brouillon à valider** (02/12/2026). Aucune ligne de code avant validation.

---

## 1. Problématique et objectifs

**Besoin.** Les étudiants subissent un stress important (examens, charge de travail, organisation), mais :
- prendre rendez-vous avec le psychiatre de l'institut demande une démarche (se déplacer, se justifier) qui décourage ;
- en dehors des consultations, rien ne les aide à gérer leur stress au quotidien ;
- les conseils génériques de gestion du temps ne tiennent pas compte de *leur* emploi du temps ni de *leurs* examens.

> Aucune statistique n'est citée ici. Toute donnée chiffrée utilisée dans la présentation devra avoir une source vérifiée.

**Problématique.** Comment faciliter l'accès des étudiants au soutien psychologique de l'institut tout en leur offrant une aide immédiate et personnalisée pour gérer leur stress et leur temps, sans compromettre la confidentialité de données de santé sensibles ?

**Objectifs.**
1. Réserver un rendez-vous avec le psychiatre en quelques clics, **sans justification** (pas de motif demandé).
2. Proposer un chatbot de soutien disponible à tout moment, qui **ne remplace jamais** un professionnel et oriente vers le psychiatre ou les urgences.
3. Personnaliser les conseils de gestion du temps à partir de l'emploi du temps et des dates d'examens de l'étudiant.
4. Protéger les données : chiffrement, contrôle d'accès par rôle, consentement, droit à l'effacement.

---

## 2. Rôles et cas d'utilisation

| Rôle | Création du compte | Peut… |
|---|---|---|
| **Étudiant** | Inscription libre (avec consentement) | Gérer son emploi du temps et ses examens, discuter avec le chatbot, demander, consulter et annuler ses RDV, supprimer son historique ou son compte |
| **Psychiatre** | Créé par l'admin | Générer et bloquer ses créneaux, confirmer, refuser ou annuler les RDV, rédiger des notes privées chiffrées |
| **Administrateur** | Superutilisateur Django | Gérer les comptes et les données via l'admin Django (les champs chiffrés n'y apparaissent pas en clair) |

```mermaid
flowchart LR
  E((Étudiant)) --> UC1[S'inscrire / se connecter]
  E --> UC2[Gérer son emploi du temps - CRUD]
  E --> UC3[Gérer ses examens - CRUD]
  E --> UC4[Discuter avec le chatbot]
  E --> UC5[Demander / annuler un RDV]
  E --> UC6[Supprimer son historique / son compte]
  P((Psychiatre)) --> UC7[Générer / bloquer ses créneaux]
  P --> UC8[Confirmer / refuser / annuler un RDV]
  P --> UC9[Notes privées chiffrées]
  A((Admin)) --> UC10[Gérer les comptes via l'admin Django]
  UC4 -. détresse détectée .-> UC11[Protocole de crise]
  UC4 -. bouton .-> UC5
```

---

## 3. Fonctionnalités

### MVP obligatoire pour le 04/12

**Comptes et sécurité**
- Inscription des étudiants (nom, e-mail, mot de passe, case de consentement obligatoire), connexion et déconnexion par session.
- Rôles étudiant et psychiatre, chaque page étant protégée par rôle.
- Page « Confidentialité » et suppression de son compte avec toutes ses données.
- Bannière « données fictives uniquement » sur la version de démonstration.

**Rendez-vous**
- Créneaux le **mardi de 8 h à 14 h, par tranches de 30 min** (12 par mardi). Le psychiatre les génère pour les semaines à venir et peut bloquer ou débloquer un créneau.
- L'étudiant voit les créneaux libres et fait une demande, sans motif.
- Statuts : `en_attente` → `confirme` ou `refuse` ; `annule` à tout moment avant l'heure du RDV, par l'étudiant ou le psychiatre. Pour reporter, on annule puis on fait une nouvelle demande.
- Notifications dans l'application (badge et liste) quand un RDV change de statut.
- Notes privées du psychiatre sur un RDV, **chiffrées** et visibles par lui seul.

**Emploi du temps et examens**
- CRUD des cours (jour, heure de début, heure de fin, matière, salle).
- CRUD des examens (matière, date, heure).
- Grille de la semaine affichant les cours et les **créneaux libres** en couleur.

**Chatbot**
- Interface de chat (HTMX), avec un **avertissement permanent** : « ne remplace pas un professionnel ».
- **Détection de crise par règles**, exécutée *avant* tout appel à l'IA. Si elle se déclenche, le chatbot affiche un message de crise fixe, les numéros d'urgence, le contact de l'institut et un bouton « Prendre rendez-vous » mis en avant. L'IA n'est pas appelée.
- **Moteur IA** : Groq (principal) et Gemini (secours) via une interface compatible OpenAI, configurés dans le `.env`. Le contexte envoyé contient la date du jour, l'emploi du temps, les examens et les derniers messages, mais **jamais le nom ni l'e-mail**.
- **Repli à règles** automatique si l'IA est indisponible (pas de clé, pas d'Internet, quota atteint). Il reconnaît des intentions par mots-clés (stress des examens, sommeil, anxiété, organisation) et calcule des conseils à partir des vrais créneaux libres.
- Persona : bienveillant, ne pose aucun diagnostic, ne prescrit rien, oriente vers le psychiatre.
- Bouton « Prendre rendez-vous » toujours visible sous le chat.
- Historique **chiffré en base**, que l'étudiant peut effacer en un clic. Le psychiatre n'y a pas accès.

**Interface**
- Bootstrap 5, responsive (mobile et ordinateur), en français. Textes marqués pour la traduction dès le départ (`gettext`) et sélecteur de langue prêt.
- Style défini à partir du dossier `inspo/` et des règles UX/UI que vous fournirez.

### Bonus si le temps le permet (dans cet ordre)
1. **Import de l'emploi du temps depuis un PDF ou une image** avec un écran d'aperçu et de correction avant l'enregistrement. Approche à choisir selon le fichier réel : analyse du texte du PDF sans IA, ou IA capable de lire les images.
2. **Mise en ligne** sur PythonAnywhere, pour que les étudiants testent sur leur téléphone (vérifier que l'API IA est autorisée sur le plan gratuit).
3. **Traductions anglaise puis arabe** (avec la mise en page de droite à gauche via Bootstrap RTL).
4. Planning de révision généré automatiquement dans les créneaux libres.

---

## 4. Modèle de données

```mermaid
erDiagram
  UTILISATEUR ||--o{ CRENEAU : "propose (psychiatre)"
  UTILISATEUR ||--o{ RENDEZ_VOUS : "demande (étudiant)"
  CRENEAU ||--o{ RENDEZ_VOUS : "réservé par"
  UTILISATEUR ||--o{ NOTIFICATION : reçoit
  UTILISATEUR ||--o{ COURS : "a (étudiant)"
  UTILISATEUR ||--o{ EXAMEN : "a (étudiant)"
  UTILISATEUR ||--o{ MESSAGE_CHAT : "échange (étudiant)"

  UTILISATEUR {
    int id PK
    string username
    string email
    string first_name
    string last_name
    string password "haché PBKDF2"
    string role "etudiant | psychiatre"
    datetime consentement_le
  }
  CRENEAU {
    int id PK
    int psychiatre_id FK
    datetime debut
    datetime fin
    bool bloque
  }
  RENDEZ_VOUS {
    int id PK
    int etudiant_id FK
    int creneau_id FK
    string statut "en_attente | confirme | refuse | annule"
    text note_privee "CHIFFRÉE"
    datetime cree_le
    datetime modifie_le
  }
  NOTIFICATION {
    int id PK
    int destinataire_id FK
    string message
    bool lue
    datetime cree_le
  }
  COURS {
    int id PK
    int etudiant_id FK
    int jour "0=lundi … 5=samedi"
    time heure_debut
    time heure_fin
    string matiere
    string salle
  }
  EXAMEN {
    int id PK
    int etudiant_id FK
    string matiere
    date date
    time heure
  }
  MESSAGE_CHAT {
    int id PK
    int etudiant_id FK
    string auteur "etudiant | bot"
    text contenu "CHIFFRÉ"
    bool crise_detectee
    string source "ia | regles | crise"
    datetime cree_le
  }
```

Contraintes principales :
- `CRENEAU` : unicité de (`psychiatre`, `debut`).
- `RENDEZ_VOUS` : au plus **un RDV actif** (`en_attente` ou `confirme`) par créneau, garanti par une contrainte d'unicité conditionnelle.
- `COURS` : `heure_fin` doit être après `heure_debut`.

---

## 5. Architecture et stack

```mermaid
flowchart LR
  N[Navigateur<br/>HTML + Bootstrap 5 + HTMX] -- HTTP / session + CSRF --> D
  subgraph D[Django 5.2 - architecture MVT]
    U[urls.py] --> V[Vues + contrôle des rôles]
    V --> F[Formulaires - validation serveur]
    V --> T[Templates]
    V --> M[Modèles / ORM]
    V --> C[Service chatbot]
  end
  M --> S[(SQLite)]
  C -- détection de crise par règles --> C
  C -- API compatible OpenAI --> G[Groq]
  C -. secours .-> GM[Gemini]
  C -. hors ligne .-> R[Moteur à règles]
```

Applications Django :
- `comptes` : utilisateur personnalisé, inscription, rôles, confidentialité.
- `rendezvous` : créneaux, RDV, notes, notifications.
- `planning` : cours, examens, grille de la semaine.
- `chatbot` : interface, crise, IA, règles, historique.

| Élément | Choix |
|---|---|
| Langage | Python 3 (version exacte vérifiée à l'installation) |
| Framework | **Django 5.2 LTS** |
| Front-end | Templates Django, Bootstrap 5, HTMX |
| Base de données | SQLite (ORM Django) |
| IA | SDK `openai` pointé vers Groq ou Gemini (`base_url` dans `.env`) |
| Chiffrement | `cryptography` (Fernet, AES-128 + HMAC), clé dans `.env` |
| Configuration | `python-dotenv` |

### Justification du framework

| | Django (retenu) | Flask + Jinja | React/Next.js + API Node |
|---|---|---|---|
| Authentification, sessions, hachage | Intégrés | Extensions à assembler | À construire (JWT…) |
| Admin des données | Généré automatiquement | Non | Non |
| ORM et migrations | Intégrés | SQLAlchemy à ajouter | Prisma ou autre à ajouter |
| Sécurité (CSRF, XSS, injection SQL) | Activée par défaut | Partielle, à configurer | À configurer |
| Effort pour 2 jours | **Faible** | Moyen | Élevé (deux applications) |

- **Avantages de Django** : « batteries incluses », sécurité par défaut (essentiel pour des données de santé), architecture MVT claire à expliquer, interface d'admin gratuite, version LTS stable.
- **Limites de Django** : plus lourd que Flask pour un petit projet, interface moins dynamique qu'une SPA React (compensée par HTMX), et SQLite peu adapté à une forte charge (la migration vers PostgreSQL ne demande qu'une ligne de configuration).

---

## 6. Sécurité et protection des données

| Mesure | Mise en œuvre |
|---|---|
| Mots de passe | Hachage PBKDF2 (par défaut dans Django), validateurs : 8 caractères minimum, pas trop courant, pas entièrement numérique, pas trop proche du nom |
| Validation des entrées | Django Forms côté serveur pour **toutes** les saisies (heures cohérentes, dates futures, longueur des messages…) |
| CSRF, XSS, injection SQL | Jeton CSRF sur tous les formulaires et requêtes HTMX ; échappement automatique dans les templates ; ORM (aucune requête SQL écrite à la main) |
| Contrôle d'accès | `login_required` et un décorateur de rôle ; chaque requête vérifie la propriété des données (un étudiant ne peut voir que ses propres données) |
| Chiffrement au repos | Messages du chat et notes du psychiatre chiffrés avec Fernet ; clé dans `.env` |
| Secrets | `.env` (exclu de Git), `.env.example` fourni ; `DEBUG=False` et `ALLOWED_HOSTS` en ligne |
| Brute force | Blocage temporaire après 5 connexions ratées |
| Minimisation | Aucun motif de RDV demandé ; ni nom ni e-mail envoyés à l'IA |
| Consentement et effacement | Case de consentement obligatoire et datée ; suppression de l'historique et du compte |
| Cadre légal | Loi organique tunisienne n° 2004-63 sur les données personnelles (INPDP) — **à vérifier avant de la citer** |

**Protocole de crise.** Tous les numéros sont regroupés dans un seul fichier de configuration et restent marqués **« À VÉRIFIER »** tant que vous ne les avez pas confirmés :

| Service | Numéro | Statut |
|---|---|---|
| SAMU | 190 | À vérifier (de mémoire) |
| Police | 197 | À vérifier (de mémoire) |
| Écoute psychologique (élèves, lancée le 27/10/2026) | 80 106 080 | À vérifier : accessible aux étudiants ? |
| Écoute psychologique (étudiants, essai en octobre 2025) | 80 101 919 | Probablement expiré : **à retirer si non confirmé** |
| Ministère de la Santé, soutien psychologique | 80 105 050 | À vérifier : toujours actif ? |
| Contact de l'institut | — | **À fournir** |

---

## 7. Plan de développement

Un commit Git par étape fonctionnelle. Les commandes `git push` sont **données à Hedi, qui les exécute lui-même**.

| # | Étape | Estimation |
|---|---|---|
| 0 | Initialisation : Git, venv, projet Django, `.env`, gabarit de base Bootstrap, applications | 1 h |
| 1 | Comptes : utilisateur personnalisé et rôles, inscription avec consentement, connexion, tableaux de bord par rôle, admin | 1 h 30 |
| 2 | Rendez-vous : génération et blocage des créneaux, demande, confirmation, refus, annulation, notifications | 3 h |
| 3 | Notes privées chiffrées (champ chiffré réutilisable) | 45 min |
| 4 | Planning : CRUD des cours et des examens, grille de la semaine et créneaux libres | 2 h |
| 5 | Chatbot, partie 1 : interface HTMX, avertissement, détection de crise, repli à règles, historique chiffré et effacement | 2 h 30 |
| 6 | Chatbot, partie 2 : intégration de Groq et Gemini avec contexte du planning, bascule automatique | 1 h 30 |
| 7 | Sécurité : blocage après échecs, confidentialité, suppression du compte, revue des permissions, tests | 1 h 30 |
| 8 | Données de démo (seed), design final d'après `inspo/`, tests sur mobile | 2 h |
| 9 | Livrables : README, DEMO.md, schémas PNG, PPTX et PDF, questions du jury, script du zip | 3 h |
| | **Total du MVP** | **environ 19 h** |
| B1 | Import PDF ou image | 2 à 3 h |
| B2 | Mise en ligne sur PythonAnywhere | 2 à 3 h |
| B3 | Traductions anglaise et arabe (RTL) | 3 à 4 h |

⚠️ **19 h pour le MVP sur moins de deux jours, c'est serré.** Si une étape dépasse son estimation, on supprime d'abord les bonus, puis on simplifie la grille de la semaine (affichée sous forme de liste). Le chatbot, les RDV et la sécurité restent intouchables.

**Plan de secours officiel :** le cahier des charges prévoit une **Modalité 1** (cadrage le 04/12, soutenance finale le 11/12) pour les projets non terminés. Si l'application n'est pas démontrable le 03/12 au soir, il faudra en parler à l'enseignante.
