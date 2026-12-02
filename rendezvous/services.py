"""
Règles métier des rendez-vous, séparées des vues pour être testables et
lisibles. Chaque fonction vérifie elle-même ses conditions : une vue ne
peut pas les contourner.

En cas de règle non respectée, on lève `RegleRendezVous` avec un message
destiné à l'utilisateur (clair et constructif, cf. docs/UX.md).
"""

from datetime import datetime, time, timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Creneau, Notification, RendezVous

# Horaires de consultation (SPEC : mardi, 8 h - 14 h, séances de 30 min)
JOUR_CONSULTATION = 1          # lundi = 0, mardi = 1
HEURE_DEBUT = time(8, 0)
HEURE_FIN = time(14, 0)
DUREE = timedelta(minutes=30)
SEMAINES_A_GENERER = 8


class RegleRendezVous(Exception):
    """Une règle métier empêche l'action ; le message est affiché tel quel."""


def formater(dt):
    """« mardi 8 décembre à 9 h 30 » (heure locale de Tunis)."""
    from django.utils.formats import date_format
    local = timezone.localtime(dt)
    return f"{date_format(local, 'l j F')} à {local.hour} h {local.minute:02d}"


def notifier(destinataire, message):
    Notification.objects.create(destinataire=destinataire, message=message)


# --- Psychiatre : créneaux ---------------------------------------------------------

def generer_creneaux(psychiatre, semaines=SEMAINES_A_GENERER):
    """Crée les créneaux des prochains mardis (8 h - 14 h, toutes les 30 min).
    Ne crée pas de doublons : relancer la fonction est sans danger.
    Renvoie le nombre de créneaux réellement créés."""
    maintenant = timezone.localtime()
    jour = maintenant.date()
    jour += timedelta(days=(JOUR_CONSULTATION - jour.weekday()) % 7)  # prochain mardi (ou aujourd'hui)

    crees = 0
    for _ in range(semaines):
        debut = timezone.make_aware(datetime.combine(jour, HEURE_DEBUT))
        fin_journee = timezone.make_aware(datetime.combine(jour, HEURE_FIN))
        while debut + DUREE <= fin_journee:
            if debut > maintenant:  # jamais de créneau dans le passé
                _, cree = Creneau.objects.get_or_create(
                    psychiatre=psychiatre, debut=debut, defaults={"fin": debut + DUREE}
                )
                crees += cree
            debut += DUREE
        jour += timedelta(weeks=1)
    return crees


def basculer_blocage(psychiatre, creneau):
    """Bloque ou débloque un créneau du psychiatre."""
    if creneau.psychiatre_id != psychiatre.pk:
        raise RegleRendezVous("Ce créneau ne fait pas partie de votre agenda.")
    if creneau.est_passe:
        raise RegleRendezVous("Ce créneau est déjà passé.")
    if not creneau.bloque and creneau.rdv_actif():
        raise RegleRendezVous(
            "Un étudiant a déjà demandé ce créneau. Annulez d'abord le rendez-vous pour pouvoir le bloquer."
        )
    creneau.bloque = not creneau.bloque
    creneau.save(update_fields=["bloque"])
    return creneau


def creneaux_disponibles():
    """Créneaux futurs, non bloqués et sans rendez-vous actif."""
    return (
        Creneau.objects.filter(debut__gt=timezone.now(), bloque=False)
        .exclude(rendezvous__statut__in=RendezVous.STATUTS_ACTIFS)
        .select_related("psychiatre")
    )


# --- Étudiant : demande -------------------------------------------------------------

def rdv_a_venir(etudiant):
    """Le rendez-vous actif et futur de l'étudiant (au plus un)."""
    return (
        RendezVous.objects.filter(
            etudiant=etudiant, statut__in=RendezVous.STATUTS_ACTIFS, creneau__debut__gt=timezone.now()
        )
        .select_related("creneau__psychiatre")
        .first()
    )


def demander(etudiant, creneau):
    """L'étudiant demande un créneau. Un seul rendez-vous à venir à la fois."""
    if rdv_a_venir(etudiant):
        raise RegleRendezVous(
            "Tu as déjà un rendez-vous à venir. Annule-le d'abord si tu veux en choisir un autre."
        )
    if creneau.est_passe or creneau.bloque:
        raise RegleRendezVous("Ce créneau n'est plus disponible. Choisis-en un autre dans la liste.")
    try:
        # La contrainte d'unicité de la base protège contre deux demandes simultanées
        with transaction.atomic():
            rdv = RendezVous.objects.create(etudiant=etudiant, creneau=creneau)
    except IntegrityError:
        raise RegleRendezVous(
            "Ce créneau vient d'être demandé par quelqu'un d'autre. Choisis-en un autre dans la liste."
        )
    notifier(creneau.psychiatre, f"Nouvelle demande de {etudiant.get_full_name()} pour le {formater(creneau.debut)}.")
    return rdv


# --- Psychiatre : réponse -----------------------------------------------------------

def _verifier_psychiatre(psychiatre, rdv):
    if rdv.creneau.psychiatre_id != psychiatre.pk:
        raise RegleRendezVous("Ce rendez-vous ne fait pas partie de votre agenda.")
    if rdv.statut != RendezVous.Statut.EN_ATTENTE:
        raise RegleRendezVous("Cette demande a déjà été traitée.")
    if rdv.creneau.est_passe:
        raise RegleRendezVous("Ce créneau est déjà passé.")


def confirmer(psychiatre, rdv):
    _verifier_psychiatre(psychiatre, rdv)
    rdv.statut = RendezVous.Statut.CONFIRME
    rdv.save(update_fields=["statut", "modifie_le"])
    notifier(rdv.etudiant, f"Ton rendez-vous du {formater(rdv.creneau.debut)} est confirmé.")
    return rdv


def refuser(psychiatre, rdv):
    _verifier_psychiatre(psychiatre, rdv)
    rdv.statut = RendezVous.Statut.REFUSE   # le créneau redevient libre
    rdv.save(update_fields=["statut", "modifie_le"])
    notifier(rdv.etudiant, f"Ta demande du {formater(rdv.creneau.debut)} n'a pas pu être acceptée. "
                           f"Tu peux choisir un autre créneau.")
    return rdv


# --- Annulation (étudiant ou psychiatre) ----------------------------------------------

def annuler(utilisateur, rdv):
    est_etudiant = rdv.etudiant_id == utilisateur.pk
    est_psychiatre = rdv.creneau.psychiatre_id == utilisateur.pk
    if not (est_etudiant or est_psychiatre):
        raise RegleRendezVous("Ce rendez-vous ne te concerne pas.")
    if not rdv.peut_etre_annule:
        raise RegleRendezVous("Ce rendez-vous ne peut plus être annulé (déjà passé ou déjà terminé).")
    rdv.statut = RendezVous.Statut.ANNULE   # le créneau redevient libre
    rdv.save(update_fields=["statut", "modifie_le"])
    quand = formater(rdv.creneau.debut)
    if est_etudiant:
        notifier(rdv.creneau.psychiatre, f"{rdv.etudiant.get_full_name()} a annulé le rendez-vous du {quand}.")
    else:
        notifier(rdv.etudiant, f"Le psychiatre a annulé ton rendez-vous du {quand}. "
                               f"Tu peux choisir un autre créneau.")
    return rdv
