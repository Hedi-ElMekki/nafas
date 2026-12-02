"""
Configuration du projet Django « Nafas ».

Toutes les valeurs sensibles ou propres à une machine (clé secrète, mode
debug, clés d'API, clé de chiffrement) sont lues dans le fichier `.env`,
qui n'est jamais versionné dans Git. Voir `.env.example`.

Documentation : https://docs.djangoproject.com/fr/5.2/ref/settings/
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# Racine du projet (dossier qui contient manage.py)
BASE_DIR = Path(__file__).resolve().parent.parent

# Charge les variables du fichier .env dans l'environnement
load_dotenv(BASE_DIR / ".env")


def env(nom, defaut=None, obligatoire=False):
    """Lit une variable d'environnement ; s'arrête avec un message clair
    si une variable obligatoire est absente."""
    # Une valeur vide (« NOM= » dans .env) compte comme absente : on prend la valeur par défaut
    valeur = os.environ.get(nom) or defaut
    if obligatoire and not valeur:
        raise ImproperlyConfigured(
            f"La variable {nom} est manquante : copiez .env.example en .env "
            f"puis complétez-le (voir README)."
        )
    return valeur


def env_bool(nom, defaut=False):
    return str(env(nom, defaut)).lower() in ("1", "true", "yes", "oui")


# --- Sécurité de base ---------------------------------------------------------

# Clé utilisée par Django pour signer les sessions et les jetons CSRF
SECRET_KEY = env("DJANGO_SECRET_KEY", obligatoire=True)

# Ne jamais laisser DEBUG=True en ligne : il afficherait le code et la config
DEBUG = env_bool("DJANGO_DEBUG", False)

# Noms de domaine autorisés à servir l'application
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# Clé de chiffrement Fernet des données sensibles (messages du chat, notes du psychiatre)
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY", obligatoire=True)


# Affiche le bandeau « version de démonstration, pas de données réelles »
BANDEAU_DEMO = env_bool("NAFAS_BANDEAU_DEMO", True)


# --- Applications -------------------------------------------------------------

INSTALLED_APPS = [
    # Applications fournies par Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",  # dates relatives (« il y a 5 minutes »)
    # Applications de Nafas
    "comptes",      # utilisateurs, rôles, inscription, confidentialité
    "rendezvous",   # créneaux, rendez-vous, notes, notifications
    "planning",     # emploi du temps, examens
    "chatbot",      # conversation, détection de crise, IA
]

# Chaque requête traverse ces couches dans l'ordre (sécurité, session, langue…)
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # sert CSS/JS/polices quand DEBUG=False
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # choix de la langue (fr / en / ar)
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",  # protection CSRF des formulaires
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # gabarits communs (base.html…)
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
                "comptes.context_processors.navigation",  # menu selon le rôle
                "comptes.context_processors.demo",        # bandeau de démonstration
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Base de données ----------------------------------------------------------
# SQLite : un simple fichier, rien à installer. Passer à PostgreSQL ne
# demanderait que de modifier ce bloc.

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Authentification ---------------------------------------------------------

# Modèle utilisateur personnalisé (ajoute le rôle et la date de consentement)
AUTH_USER_MODEL = "comptes.Utilisateur"

# Règles de mot de passe vérifiées côté serveur à l'inscription
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "comptes:connexion"
LOGIN_REDIRECT_URL = "comptes:tableau_de_bord"
LOGOUT_REDIRECT_URL = "comptes:connexion"

# Session courte : l'application peut être ouverte sur un PC partagé
SESSION_COOKIE_AGE = 2 * 60 * 60          # 2 heures
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True            # cookie inaccessible au JavaScript

# --- Sécurité en ligne (DEBUG=False) ---------------------------------------------------------
# Activés si DJANGO_HTTPS=True (par défaut : dès que DEBUG=False). Pour une démo locale
# « comme en production » (DEBUG=False) mais en HTTP, mettre DJANGO_HTTPS=False.
HTTPS = env_bool("DJANGO_HTTPS", not DEBUG)
if HTTPS:
    SESSION_COOKIE_SECURE = True          # cookies envoyés uniquement en HTTPS
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SSL_REDIRECT", True)        # HTTP -> HTTPS
    # HSTS : le navigateur n'utilisera plus que HTTPS pour ce site (durée en secondes)
    SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "3600"))
    # Pas d'« includeSubDomains » ni de « preload » : sur un sous-domaine d'hébergeur
    # (ex. nafas.pythonanywhere.com), on ne contrôle pas les autres sous-domaines.
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]
    # Derrière l'hébergeur, HTTPS est terminé par un proxy qui l'indique dans cet en-tête
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Origines autorisées pour les formulaires en HTTPS (ex. https://nafas.pythonanywhere.com)
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

# Protections actives en permanence (valeurs explicites pour la lisibilité)
X_FRAME_OPTIONS = "DENY"                       # interdit d'afficher Nafas dans une iframe (clickjacking)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
CSRF_COOKIE_HTTPONLY = True                    # le jeton est lu dans la page (HTMX), pas dans le cookie
CSRF_FAILURE_VIEW = "comptes.views.erreur_csrf"  # page « session expirée » lisible

# Cache en mémoire : utilisé pour compter les échecs de connexion
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


# --- Langues et fuseau horaire --------------------------------------------------

LANGUAGE_CODE = "fr"
# Seul le français est activé tant que les traductions n'existent pas :
# sinon un navigateur réglé en anglais recevrait des dates en anglais au
# milieu de textes en français. Bonus prévu : ajouter ("en", "English")
# et ("ar", "العربية") une fois les fichiers de traduction créés.
LANGUAGES = [
    ("fr", "Français"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = "Africa/Tunis"
USE_I18N = True
USE_TZ = True


# --- Fichiers statiques (CSS, polices, images) ------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # rempli par « collectstatic » (DEBUG=False / mise en ligne)
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Fichiers statiques compressés par WhiteNoise (gzip / brotli)
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}


# --- Chatbot : fournisseurs d'IA compatibles avec l'API OpenAI ----------------------
# Groq en principal, Gemini en secours. Sans clé, le chatbot passe
# automatiquement sur son moteur à règles.

CHATBOT_FOURNISSEURS = [
    {
        "nom": "groq",
        "cle": env("GROQ_API_KEY", ""),
        "url": env("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        "modele": env("GROQ_MODEL", ""),
    },
    {
        "nom": "gemini",
        "cle": env("GEMINI_API_KEY", ""),
        "url": env("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/"),
        "modele": env("GEMINI_MODEL", ""),
    },
]
CHATBOT_DELAI_SECONDES = int(env("CHATBOT_DELAI_SECONDES", "15"))
