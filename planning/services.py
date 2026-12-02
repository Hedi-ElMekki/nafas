"""
Calculs sur le planning : créneaux libres et examens à venir.

`creneaux_libres` est aussi utilisé par le chatbot (étape 5) pour proposer
des révisions et des pauses dans les VRAIS trous de l'emploi du temps.
"""

from datetime import time

from django.utils import timezone

from .models import Cours, Examen

# Plage de la journée prise en compte pour les créneaux libres
DEBUT_JOURNEE = time(8, 0)
FIN_JOURNEE = time(18, 0)
DUREE_LIBRE_MIN = 45  # minutes : en dessous, ce n'est qu'une pause


def en_minutes(t):
    return t.hour * 60 + t.minute


def en_heure(minutes):
    return time(minutes // 60, minutes % 60)


def creneaux_libres(etudiant, duree_min=DUREE_LIBRE_MIN):
    """Pour chaque jour (0 = lundi … 5 = samedi), la liste des intervalles
    libres (début, fin) d'au moins `duree_min` minutes entre 8 h et 18 h."""
    debut_j, fin_j = en_minutes(DEBUT_JOURNEE), en_minutes(FIN_JOURNEE)
    libres = {}
    for jour in Cours.Jour.values:
        occupes = sorted(
            (en_minutes(c.heure_debut), en_minutes(c.heure_fin))
            for c in etudiant.cours.all() if c.jour == jour
        )
        intervalles, curseur = [], debut_j
        for debut, fin in occupes:
            if debut - curseur >= duree_min:
                intervalles.append((en_heure(curseur), en_heure(min(debut, fin_j))))
            curseur = max(curseur, fin)
        if fin_j - curseur >= duree_min:
            intervalles.append((en_heure(curseur), en_heure(fin_j)))
        libres[jour] = [(d, f) for d, f in intervalles if d < f]
    return libres


def examens_a_venir(etudiant):
    return Examen.objects.filter(etudiant=etudiant, date__gte=timezone.localdate())


def chevauchement(etudiant, jour, debut, fin, exclure_pk=None):
    """Le cours existant qui chevauche l'intervalle proposé, s'il y en a un."""
    cours = Cours.objects.filter(etudiant=etudiant, jour=jour, heure_debut__lt=fin, heure_fin__gt=debut)
    if exclure_pk:
        cours = cours.exclude(pk=exclure_pk)
    return cours.first()
