"""
Protection contre les attaques par force brute sur la connexion.

Après MAX_ECHECS tentatives ratées pour une même adresse e-mail, la
connexion à ce compte est bloquée pendant DUREE_BLOCAGE. Le compteur est
gardé dans le cache de Django (en mémoire) et remis à zéro après une
connexion réussie.
"""

from django.core.cache import cache

MAX_ECHECS = 5
DUREE_BLOCAGE = 15 * 60  # secondes


def _cle(email):
    return f"echecs-connexion:{email.strip().lower()}"


def est_bloque(email):
    return cache.get(_cle(email), 0) >= MAX_ECHECS


def enregistrer_echec(email):
    cle = _cle(email)
    cache.add(cle, 0, DUREE_BLOCAGE)              # crée le compteur s'il n'existe pas
    try:
        return cache.incr(cle)
    except ValueError:                             # expiré entre-temps
        cache.set(cle, 1, DUREE_BLOCAGE)
        return 1


def reinitialiser(email):
    cache.delete(_cle(email))
