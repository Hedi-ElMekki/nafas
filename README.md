# Nafas — guide d'installation et d'utilisation

**Nafas** (نفس, « souffle ») est une application web de santé mentale pour les étudiants de l'ISTMT :

- **prise de rendez-vous** avec le psychiatre de l'institut, sans motif à donner ;
- **Galet**, un chatbot de gestion du stress (IA avec repli automatique hors ligne, protocole de crise) ;
- **planning** (cours et examens) utilisé par Galet pour proposer des révisions dans les vrais créneaux libres.

Mini-projet Développement Web — CI-GBM2TIS, ISTMT, Université de Tunis El Manar, 2026-2027.
Binôme : **Hedi El Mekki** et **Maram Mansri**.

![Nafas : conversation avec Galet](docs/captures/bureau-chat-ia.png)

---

## 1. Prérequis

| Outil | Version testée | Vérifier avec |
|---|---|---|
| Python | 3.10 à 3.14 (testé avec 3.14.7) | `python3 --version` |
| pip | inclus avec Python | `pip --version` |
| Git | toute version récente | `git --version` |
| Navigateur | Chrome, Firefox, Edge récents | — |

Aucune base de données à installer : Nafas utilise **SQLite** (un simple fichier).
Bootstrap, HTMX, les icônes et la police sont **inclus dans le projet** : l'application fonctionne sans Internet
(seules les réponses IA du chatbot en ont besoin, avec un repli automatique sinon).

## 2. Installation

```bash
# 1. Récupérer le code (ou décompresser l'archive .zip)
git clone https://github.com/Hedi-ElMekki/nafas.git
cd nafas

# 2. Créer un environnement virtuel Python et l'activer
python3 -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate

# 3. Installer les dépendances (versions figées)
pip install -r requirements.txt
```

## 3. Configuration (`.env`)

Les secrets ne sont **jamais** dans le code : ils sont lus dans un fichier `.env`, exclu de Git.

```bash
cp .env.example .env               # Windows : copy .env.example .env
```

Générer puis coller les deux clés obligatoires dans `.env` :

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"   # -> DJANGO_SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"       # -> FIELD_ENCRYPTION_KEY
```

| Variable | Rôle | Obligatoire |
|---|---|---|
| `DJANGO_SECRET_KEY` | Signature des sessions et jetons CSRF | Oui |
| `FIELD_ENCRYPTION_KEY` | Chiffrement des messages du chat et des notes du psychiatre. **Si elle est perdue, ces données deviennent illisibles.** | Oui |
| `DJANGO_DEBUG` | `True` pour développer, `False` pour la démo et la mise en ligne | Non (défaut `False`) |
| `DJANGO_HTTPS` | Impose HTTPS (cookies sécurisés, HSTS). Mettre `False` pour une démo locale en `DEBUG=False` | Non (défaut : `True` si `DEBUG=False`) |
| `GROQ_API_KEY`, `GROQ_MODEL` | IA principale du chatbot ([console.groq.com](https://console.groq.com), gratuit) | Non |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | IA de secours ([aistudio.google.com](https://aistudio.google.com)) | Non |
| `NAFAS_MOT_DE_PASSE_DEMO` | Mot de passe des comptes de démo | Non (défaut `Nafas-demo-2026`) |

Sans clé d'IA, Galet répond avec son **moteur à règles** : l'application reste entièrement utilisable.

> ⚠️ Après toute modification de `.env`, **redémarrer le serveur** (Ctrl+C puis relancer) : il ne relit pas ce fichier à chaud.

## 4. Initialiser la base et les données de démonstration

```bash
python manage.py migrate           # crée les tables dans db.sqlite3
python manage.py charger_demo      # crée les comptes et données de démo (relançable sans risque)
```

`charger_demo` supprime puis recrée **uniquement** les comptes `@nafas.test` : à relancer avant chaque démonstration
pour repartir d'un état propre.

## 5. Lancer l'application

**Mode développement** (pages d'erreur détaillées) :

```bash
python manage.py runserver
```

**Mode « production » en local** (recommandé pour la soutenance : vraies pages d'erreur, aucune info technique affichée) :

```bash
python manage.py collectstatic --noinput
DJANGO_DEBUG=False DJANGO_HTTPS=False python manage.py runserver
# Windows (PowerShell) : $env:DJANGO_DEBUG="False"; $env:DJANGO_HTTPS="False"; python manage.py runserver
```

Ouvrir **http://127.0.0.1:8000**.

## 6. Comptes de test

Mot de passe commun : **`Nafas-demo-2026`**

| Compte | Rôle | Contenu de démonstration |
|---|---|---|
| `etudiant@nafas.test` | Étudiante (Amira) | Emploi du temps réel de GBM2, 3 examens, RDV confirmé, conversation |
| `youssef@nafas.test` | Étudiant | Demande de RDV en attente, RDV passé |
| `salma@nafas.test` | Étudiante | Compte vide (premiers pas) |
| `psy@nafas.test` | Psychiatre (Yasmine) | 96 créneaux, 1 demande à traiter, notes privées |
| `admin@nafas.test` | Administrateur | Interface http://127.0.0.1:8000/admin/ |

Toutes les personnes et données de démonstration sont **fictives**.

## 7. Guide d'utilisation par rôle

### Étudiant
1. **Créer un compte** (page d'accueil) : prénom, nom, e-mail, mot de passe et consentement.
2. **Parler** : écrire à Galet ou choisir une suggestion. Bouton « Prendre rendez-vous » toujours visible.
   En cas de détresse détectée, les numéros d'urgence s'affichent immédiatement.
3. **Rendez-vous** : choisir une heure un mardi (8 h-14 h), puis « Demander ce créneau ». Le psychiatre confirme ;
   la réponse s'affiche dans « Nouveautés ». Annulation possible avant l'heure.
4. **Planning** : ajouter ses cours (jour, heures, salle) et ses examens. La grille montre les créneaux libres.
5. **Mon compte** : effacer sa conversation, supprimer son compte et toutes ses données.

### Psychiatre (compte créé par l'administrateur)
1. **Créneaux** : « Ouvrir les 8 prochains mardis », puis bloquer une heure ou une journée entière (absence).
2. **Rendez-vous** : confirmer ou refuser les demandes, annuler, rédiger des **notes privées chiffrées**.

### Administrateur
- **/admin/** : créer les comptes psychiatres (rôle « Psychiatre »), gérer les utilisateurs.
  Les notes et messages chiffrés n'y apparaissent pas.

## 8. Tests automatiques

```bash
python manage.py test              # 84 tests : règles métier, sécurité, accès par rôle, chatbot (sans appel réseau)
```

## 9. Structure du projet

```
nafas/
├── config/        réglages Django (settings.py), routes principales (urls.py)
├── comptes/       utilisateurs, rôles, inscription, connexion, sécurité, données de démo
├── rendezvous/    créneaux, rendez-vous, notes chiffrées, notifications
├── planning/      cours, examens, grille de la semaine, créneaux libres
├── chatbot/       Galet : détection de crise, IA, moteur à règles
├── templates/     gabarit de base, pages d'erreur
├── static/        CSS, JS, police, logo (Bootstrap et HTMX inclus)
├── branding/      identité visuelle : logo, charte, affiches
└── docs/          guide du projet, règles UX, schémas, captures, questions du jury
```

Pour comprendre le fonctionnement complet : **[docs/GUIDE_PROJET.md](docs/GUIDE_PROJET.md)**.

## 10. Créer l'archive du code source (livrable)

```bash
bash scripts/creer_archive.sh      # -> livrables/nafas-code-source.zip (sans .env, .venv ni base de données)
```
