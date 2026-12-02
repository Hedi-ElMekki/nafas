"""
Tests du planning : créneaux libres, validations, CRUD, isolation des données.
Lancer avec : python manage.py test planning
"""

from datetime import time, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from comptes.models import Utilisateur

from . import services
from .models import Cours, Examen


def etudiant(email="etu@exemple.com"):
    return Utilisateur.objects.create_user(username=email, email=email, password="souffle-calme-2026",
                                           first_name="Etu", last_name="Test")


def cours(etu, jour, debut, fin, matiere="Dev WEB"):
    return Cours.objects.create(etudiant=etu, jour=jour, heure_debut=time(*debut), heure_fin=time(*fin), matiere=matiere)


class CreneauxLibresTests(TestCase):
    def test_trous_de_45_min_ou_plus_entre_8h_et_18h(self):
        etu = etudiant()
        cours(etu, 0, (8, 30), (10, 0))
        cours(etu, 0, (10, 15), (11, 45))      # trou de 15 min : ignoré
        cours(etu, 0, (12, 45), (14, 45))
        libres = services.creneaux_libres(etu)
        self.assertEqual(libres[0], [(time(11, 45), time(12, 45)), (time(14, 45), time(18, 0))])
        self.assertEqual(libres[2], [(time(8, 0), time(18, 0))])   # mercredi sans cours

    def test_cours_qui_se_terminent_apres_18h(self):
        etu = etudiant()
        cours(etu, 4, (16, 0), (19, 0))
        self.assertEqual(services.creneaux_libres(etu)[4], [(time(8, 0), time(16, 0))])


class CoursFormulaireTests(TestCase):
    def setUp(self):
        self.etu = etudiant()
        self.client.force_login(self.etu)
        self.url = reverse("planning:cours_ajouter")

    def test_ajout_valide(self):
        reponse = self.client.post(self.url, {"matiere": " Dev WEB ", "jour": 4, "heure_debut": "08:30",
                                              "heure_fin": "10:00", "salle": "labo 33"}, follow=True)
        self.assertContains(reponse, "Cours ajouté")
        c = Cours.objects.get()
        self.assertEqual((c.etudiant, c.matiere), (self.etu, "Dev WEB"))

    def test_fin_avant_debut(self):
        reponse = self.client.post(self.url, {"matiere": "X", "jour": 0, "heure_debut": "10:00", "heure_fin": "09:00"})
        self.assertContains(reponse, "heure de fin après")
        self.assertFalse(Cours.objects.exists())

    def test_chevauchement_refuse_mais_pas_avec_soi_meme(self):
        existant = cours(self.etu, 0, (8, 30), (10, 0), "Linux")
        reponse = self.client.post(self.url, {"matiere": "Réseaux", "jour": 0, "heure_debut": "09:30", "heure_fin": "11:00"})
        self.assertContains(reponse, "chevauche « Linux »")
        # Modifier un cours sans changer ses heures ne doit pas se signaler à lui-même
        reponse = self.client.post(reverse("planning:cours_modifier", args=[existant.pk]),
                                   {"matiere": "Linux avancé", "jour": 0, "heure_debut": "08:30", "heure_fin": "10:00"})
        self.assertRedirects(reponse, reverse("planning:semaine"))

    def test_champs_manquants_et_jour_falsifie(self):
        reponse = self.client.post(self.url, {"jour": 9})
        self.assertContains(reponse, "Indique le nom de la matière.")
        self.assertContains(reponse, "Indique l&#x27;heure de début.")
        self.assertFalse(Cours.objects.exists())

    def test_etudiant_ne_peut_pas_ecrire_pour_un_autre(self):
        autre = etudiant("autre@exemple.com")
        self.client.post(self.url, {"matiere": "X", "jour": 0, "heure_debut": "08:00", "heure_fin": "09:00",
                                    "etudiant": autre.pk})
        self.assertEqual(Cours.objects.get().etudiant, self.etu)


class ExamenTests(TestCase):
    def setUp(self):
        self.etu = etudiant()
        self.client.force_login(self.etu)

    def test_date_passee_refusee(self):
        hier = (timezone.localdate() - timedelta(days=1)).isoformat()
        reponse = self.client.post(reverse("planning:examen_ajouter"), {"matiere": "Dev WEB", "date": hier})
        self.assertContains(reponse, "Cette date est passée")
        self.assertFalse(Examen.objects.exists())

    def test_compte_a_rebours(self):
        Examen.objects.create(etudiant=self.etu, matiere="Linux", date=timezone.localdate() + timedelta(days=3))
        Examen.objects.create(etudiant=self.etu, matiere="Ancien", date=timezone.localdate() - timedelta(days=3))
        reponse = self.client.get(reverse("planning:semaine"))
        self.assertContains(reponse, "Dans 3 jours")
        self.assertNotContains(reponse, "Ancien")


class IsolationEtSuppressionTests(TestCase):
    def setUp(self):
        self.etu, self.autre = etudiant(), etudiant("autre@exemple.com")
        self.c = cours(self.autre, 1, (8, 0), (9, 0))
        self.e = Examen.objects.create(etudiant=self.autre, matiere="X", date=timezone.localdate())

    def test_donnees_d_un_autre_introuvables(self):
        self.client.force_login(self.etu)
        for route, pk in [("planning:cours_modifier", self.c.pk), ("planning:cours_supprimer", self.c.pk),
                          ("planning:examen_modifier", self.e.pk), ("planning:examen_supprimer", self.e.pk)]:
            self.assertEqual(self.client.get(reverse(route, args=[pk])).status_code, 404, route)
            self.assertEqual(self.client.post(reverse(route, args=[pk])).status_code, 404, route)
        self.assertEqual(Cours.objects.count(), 1)

    def test_suppression_apres_confirmation(self):
        self.client.force_login(self.autre)
        url = reverse("planning:cours_supprimer", args=[self.c.pk])
        self.assertContains(self.client.get(url), "Garder le cours")
        self.assertTrue(Cours.objects.exists())          # rien n'est supprimé en GET
        self.client.post(url)
        self.assertFalse(Cours.objects.exists())

    def test_grille_et_liste_mobile(self):
        self.client.force_login(self.autre)
        reponse = self.client.get(reverse("planning:semaine"))
        self.assertContains(reponse, "grid-row:2 / span 4")   # 8 h - 9 h : ligne 2, 4 quarts d'heure
        self.assertContains(reponse, "Créneau libre")
