"""
Commande : python manage.py charger_demo

Crée (ou recrée) des données de démonstration réalistes et FICTIVES :
- 1 administrateur, 1 psychiatre, 3 étudiants (adresses en @nafas.test) ;
- les créneaux des 8 prochains mardis ;
- des rendez-vous dans tous les états (confirmé avec note, en attente, passé) ;
- l'emploi du temps réel de GBM2 (sans les noms des enseignants) et des examens ;
- une courte conversation avec Galet.

Relancer la commande supprime d'abord les comptes @nafas.test (et leurs
données), puis recrée tout : on repart d'un état propre avant la soutenance.
Les autres comptes ne sont jamais touchés.

Le mot de passe commun des comptes de démo vient de NAFAS_MOT_DE_PASSE_DEMO
(.env), « Nafas-demo-2026 » par défaut. À CHANGER pour une version en ligne.
"""

import os
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from chatbot.models import MessageChat
from comptes.models import Utilisateur
from planning import donnees_demo
from rendezvous import services
from rendezvous.models import Creneau, Notification, RendezVous

DOMAINE = "@nafas.test"

# (prénom, nom, e-mail, rôle) — personnes fictives
COMPTES = [
    ("Yasmine", "Démo", "psy" + DOMAINE, "psychiatre"),
    ("Amira", "Démo", "etudiant" + DOMAINE, "etudiant"),      # compte principal de la démo
    ("Youssef", "Démo", "youssef" + DOMAINE, "etudiant"),     # a une demande en attente
    ("Salma", "Démo", "salma" + DOMAINE, "etudiant"),         # compte vide (états vides, premiers pas)
]

CONVERSATION = [
    ("etudiant", "", "Bonjour"),
    ("galet", "regles", "Salut, je suis content de te lire. Qu'est-ce qui te pèse aujourd'hui ?"),
    ("etudiant", "", "Je dors mal depuis que les partiels approchent"),
    ("galet", "ia", "Je comprends, quand les examens approchent, le sommeil est souvent le premier à en pâtir. "
                    "Essaie de garder des horaires de coucher réguliers et d'éteindre les écrans 30 minutes avant. "
                    "Si ça dure, tu peux en parler au psychiatre de l'institut, le mardi."),
]


class Command(BaseCommand):
    help = "Crée les données de démonstration (comptes @nafas.test). Relançable sans risque."

    @transaction.atomic
    def handle(self, *args, **options):
        mot_de_passe = os.environ.get("NAFAS_MOT_DE_PASSE_DEMO", "Nafas-demo-2026")

        supprimes, _ = Utilisateur.objects.filter(email__endswith=DOMAINE).delete()
        if supprimes:
            self.stdout.write(f"Anciennes données de démo supprimées ({supprimes} objets).")

        # Administrateur (interface /admin/)
        Utilisateur.objects.create_superuser(
            username="admin" + DOMAINE, email="admin" + DOMAINE, password=mot_de_passe,
            first_name="Admin", last_name="Démo",
        )
        comptes = {}
        for prenom, nom, email, role in COMPTES:
            comptes[prenom] = Utilisateur.objects.create_user(
                username=email, email=email, password=mot_de_passe, first_name=prenom, last_name=nom,
                role=role, consentement_le=timezone.now() if role == "etudiant" else None,
            )
        psy, amira, youssef = comptes["Yasmine"], comptes["Amira"], comptes["Youssef"]

        # Créneaux des 8 prochains mardis
        nb_creneaux = services.generer_creneaux(psy)
        prochains = list(Creneau.objects.filter(psychiatre=psy).order_by("debut"))
        premier_mardi = timezone.localtime(prochains[0].debut).date()

        def creneau(jour, h, m):
            debut = timezone.make_aware(datetime.combine(jour, time(h, m)))
            return Creneau.objects.get(psychiatre=psy, debut=debut)

        # Amira : RDV confirmé le premier mardi complet à 9 h, avec une note privée
        mardi = premier_mardi if creneau_existe(psy, premier_mardi, 9) else premier_mardi + timedelta(weeks=1)
        rdv = services.demander(amira, creneau(mardi, 9, 0))
        services.confirmer(psy, rdv)
        services.enregistrer_note(psy, rdv, "Premier rendez-vous. Stress lié aux partiels, sommeil perturbé. "
                                            "Proposer des exercices de respiration.")

        # Ce qui précède est « déjà vu » ; seule la demande de Youssef sera une nouveauté
        Notification.objects.filter(destinataire=psy).update(lue=True)

        # Youssef : demande en attente (le psychiatre aura une notification)
        services.demander(youssef, creneau(mardi, 10, 30))

        # Un créneau bloqué pour montrer la fonctionnalité
        services.basculer_blocage(psy, creneau(mardi + timedelta(weeks=1), 13, 30))

        # Historique : un rendez-vous passé (mardi précédent), confirmé, avec note
        passe_debut = timezone.make_aware(datetime.combine(mardi - timedelta(weeks=1), time(11, 0)))
        passe = Creneau.objects.create(psychiatre=psy, debut=passe_debut, fin=passe_debut + timedelta(minutes=30))
        RendezVous.objects.create(etudiant=youssef, creneau=passe, statut=RendezVous.Statut.CONFIRME,
                                  note_privee="Suivi : à revoir après les examens.")

        # Amira : emploi du temps réel de GBM2 + examens + conversation
        donnees_demo.charger(amira)
        for auteur, source, contenu in CONVERSATION:
            MessageChat.objects.create(etudiant=amira, auteur=auteur, source=source, contenu=contenu)

        # Les notifications d'Amira sont considérées comme lues ; celle du psy reste nouvelle
        Notification.objects.filter(destinataire=amira).update(lue=True)

        self.stdout.write(self.style.SUCCESS(
            f"Données de démo prêtes : 5 comptes, {nb_creneaux} créneaux, 3 rendez-vous, "
            f"{len(donnees_demo.EMPLOI_DU_TEMPS)} cours, {len(donnees_demo.EXAMENS)} examens."
        ))
        self.stdout.write("Comptes (mot de passe : NAFAS_MOT_DE_PASSE_DEMO, « Nafas-demo-2026 » par défaut) :")
        for email in ["admin" + DOMAINE] + [c[2] for c in COMPTES]:
            self.stdout.write(f"  - {email}")


def creneau_existe(psy, jour, heure):
    debut = timezone.make_aware(datetime.combine(jour, time(heure, 0)))
    return Creneau.objects.filter(psychiatre=psy, debut=debut).exists()
