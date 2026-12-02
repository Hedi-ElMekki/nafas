"""
Chiffrement des données sensibles « au repos » (dans la base de données).

`ChampChiffre` s'utilise comme un TextField Django, mais :
- à l'écriture, le texte est chiffré avec Fernet (AES-128 + HMAC-SHA256) ;
- à la lecture, il est déchiffré automatiquement.

Dans le fichier db.sqlite3, on ne voit donc qu'une suite illisible
(« gAAAAAB… »). La clé est lue dans .env (FIELD_ENCRYPTION_KEY) : sans
elle, les données ne peuvent pas être relues.

Utilisé pour : les notes privées du psychiatre, les messages du chatbot.
"""

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models

TEXTE_ILLISIBLE = "[Contenu illisible : la clé de chiffrement a changé]"


def _fernet():
    return Fernet(settings.FIELD_ENCRYPTION_KEY.encode())


def chiffrer(texte):
    return _fernet().encrypt(texte.encode("utf-8")).decode("ascii")


def dechiffrer(jeton):
    try:
        return _fernet().decrypt(jeton.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        # Clé différente ou donnée corrompue : on ne plante pas la page
        return TEXTE_ILLISIBLE


class ChampChiffre(models.TextField):
    """TextField chiffré de façon transparente. Une valeur vide reste vide."""

    def get_prep_value(self, value):
        # Python -> base de données : chiffrement
        value = super().get_prep_value(value)
        if value in (None, ""):
            return value
        return chiffrer(value)

    def from_db_value(self, value, expression, connection):
        # Base de données -> Python : déchiffrement
        if value in (None, ""):
            return value
        return dechiffrer(value)
