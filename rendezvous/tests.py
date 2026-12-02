"""
Tests des rendez-vous : génération des créneaux, règles métier, accès.
Lancer avec : python manage.py test rendezvous
"""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from comptes.models import Utilisateur

from . import services
from .models import Creneau, Notification, RendezVous


def utilisateur(email, role="etudiant"):
    return Utilisateur.objects.create_user(
        username=email, email=email, password="souffle-calme-2026",
        first_name=email.split("@")[0].capitalize(), last_name="Test", role=role,
    )


def creneau(psy, dans=timedelta(days=7), **kwargs):
    debut = timezone.now() + dans
    return Creneau.objects.create(psychiatre=psy, debut=debut, fin=debut + timedelta(minutes=30), **kwargs)


class GenerationTests(TestCase):
    def setUp(self):
        self.psy = utilisateur("psy@exemple.com", "psychiatre")

    def test_creneaux_uniquement_le_mardi_de_8h_a_14h(self):
        services.generer_creneaux(self.psy)
        tous = Creneau.objects.all()
        self.assertTrue(tous.exists())
        for c in tous:
            local = timezone.localtime(c.debut)
            self.assertEqual(local.weekday(), 1)                    # mardi
            self.assertTrue(8 <= local.hour < 14)
            self.assertEqual(c.fin - c.debut, timedelta(minutes=30))
            self.assertGreater(c.debut, timezone.now())             # jamais dans le passé
        # 12 créneaux par mardi complet : au moins 7 mardis complets sur 8
        self.assertGreaterEqual(tous.count(), 7 * 12)
        self.assertLessEqual(tous.count(), 8 * 12)

    def test_generation_sans_doublon(self):
        premiere = services.generer_creneaux(self.psy)
        self.assertEqual(services.generer_creneaux(self.psy), 0)
        self.assertEqual(Creneau.objects.count(), premiere)


class ReglesTests(TestCase):
    def setUp(self):
        self.psy = utilisateur("psy@exemple.com", "psychiatre")
        self.autre_psy = utilisateur("psy2@exemple.com", "psychiatre")
        self.etu = utilisateur("etu@exemple.com")
        self.etu2 = utilisateur("etu2@exemple.com")
        self.c = creneau(self.psy)

    def test_demande_notifie_le_psychiatre(self):
        rdv = services.demander(self.etu, self.c)
        self.assertEqual(rdv.statut, RendezVous.Statut.EN_ATTENTE)
        self.assertTrue(Notification.objects.filter(destinataire=self.psy).exists())

    def test_pas_de_double_reservation(self):
        services.demander(self.etu, self.c)
        with self.assertRaisesMessage(services.RegleRendezVous, "vient d'être demandé"):
            services.demander(self.etu2, self.c)

    def test_un_seul_rdv_a_venir_par_etudiant(self):
        services.demander(self.etu, self.c)
        with self.assertRaisesMessage(services.RegleRendezVous, "déjà un rendez-vous"):
            services.demander(self.etu, creneau(self.psy, timedelta(days=14)))

    def test_creneau_passe_ou_bloque_refuse(self):
        with self.assertRaises(services.RegleRendezVous):
            services.demander(self.etu, creneau(self.psy, timedelta(hours=-1)))
        with self.assertRaises(services.RegleRendezVous):
            services.demander(self.etu, creneau(self.psy, timedelta(days=3), bloque=True))

    def test_refus_libere_le_creneau(self):
        rdv = services.demander(self.etu, self.c)
        services.refuser(self.psy, rdv)
        self.assertIn(self.c, services.creneaux_disponibles())
        services.demander(self.etu2, self.c)  # un autre étudiant peut le prendre

    def test_seul_le_psychiatre_du_creneau_peut_confirmer(self):
        rdv = services.demander(self.etu, self.c)
        with self.assertRaises(services.RegleRendezVous):
            services.confirmer(self.autre_psy, rdv)
        services.confirmer(self.psy, rdv)
        self.assertTrue(Notification.objects.filter(destinataire=self.etu, message__contains="confirmé").exists())
        with self.assertRaisesMessage(services.RegleRendezVous, "déjà été traitée"):
            services.refuser(self.psy, rdv)

    def test_annulation_par_etudiant_ou_psychiatre_seulement(self):
        rdv = services.demander(self.etu, self.c)
        with self.assertRaises(services.RegleRendezVous):
            services.annuler(self.etu2, rdv)
        services.annuler(self.etu, rdv)
        self.assertEqual(rdv.statut, RendezVous.Statut.ANNULE)
        self.assertIn(self.c, services.creneaux_disponibles())

    def test_blocage_impossible_si_rdv_actif(self):
        services.demander(self.etu, self.c)
        with self.assertRaisesMessage(services.RegleRendezVous, "Annulez d'abord"):
            services.basculer_blocage(self.psy, self.c)
        libre = creneau(self.psy, timedelta(days=21))
        services.basculer_blocage(self.psy, libre)
        self.assertNotIn(libre, services.creneaux_disponibles())


class VuesTests(TestCase):
    def setUp(self):
        self.psy = utilisateur("psy@exemple.com", "psychiatre")
        self.etu = utilisateur("etu@exemple.com")
        self.etu2 = utilisateur("etu2@exemple.com")
        self.c = creneau(self.psy)

    def test_parcours_complet_demande_confirmation_annulation(self):
        self.client.force_login(self.etu)
        reponse = self.client.post(reverse("rendezvous:index"), {"creneau": self.c.pk}, follow=True)
        self.assertContains(reponse, "Demande envoyée")
        rdv = RendezVous.objects.get()

        self.client.force_login(self.psy)
        reponse = self.client.get(reverse("comptes:tableau_de_bord"))
        self.assertContains(reponse, "Traiter les demandes")
        self.assertContains(reponse, 'class="pastille"')            # notification non lue
        self.client.post(reverse("rendezvous:confirmer", args=[rdv.pk]))
        rdv.refresh_from_db()
        self.assertEqual(rdv.statut, "confirme")

        self.client.force_login(self.etu)
        self.assertContains(self.client.get(reverse("rendezvous:annuler", args=[rdv.pk])), "Garder le rendez-vous")
        self.client.post(reverse("rendezvous:annuler", args=[rdv.pk]))
        rdv.refresh_from_db()
        self.assertEqual(rdv.statut, "annule")

    def test_identifiant_de_creneau_falsifie_refuse(self):
        self.client.force_login(self.etu)
        bloque = creneau(self.psy, timedelta(days=3), bloque=True)
        for valeur in ("", "abc", "99999", bloque.pk):
            reponse = self.client.post(reverse("rendezvous:index"), {"creneau": valeur}, follow=True)
            self.assertFalse(RendezVous.objects.exists())
            self.assertContains(reponse, "alert-danger")

    def test_un_etudiant_ne_voit_pas_le_rdv_d_un_autre(self):
        rdv = services.demander(self.etu, self.c)
        self.client.force_login(self.etu2)
        self.assertEqual(self.client.get(reverse("rendezvous:annuler", args=[rdv.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("rendezvous:annuler", args=[rdv.pk])).status_code, 404)

    def test_etudiant_ne_peut_pas_confirmer(self):
        rdv = services.demander(self.etu, self.c)
        self.client.force_login(self.etu)
        self.assertEqual(self.client.post(reverse("rendezvous:confirmer", args=[rdv.pk])).status_code, 403)

    def test_confirmer_en_get_interdit(self):
        rdv = services.demander(self.etu, self.c)
        self.client.force_login(self.psy)
        self.assertEqual(self.client.get(reverse("rendezvous:confirmer", args=[rdv.pk])).status_code, 405)

    def test_psychiatre_genere_et_bloque(self):
        self.client.force_login(self.psy)
        reponse = self.client.post(reverse("rendezvous:creneaux"), follow=True)
        self.assertContains(reponse, "créneaux ajoutés")
        c = Creneau.objects.filter(rendezvous__isnull=True).last()
        self.client.post(reverse("rendezvous:basculer", args=[c.pk]))
        c.refresh_from_db()
        self.assertTrue(c.bloque)


class LangueTests(TestCase):
    def test_dates_en_francais_meme_si_navigateur_en_anglais(self):
        psy = utilisateur("psy@exemple.com", "psychiatre")
        etu = utilisateur("etu@exemple.com")
        c = creneau(psy)
        self.client.force_login(etu)
        reponse = self.client.get(reverse("rendezvous:index"), HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9")
        local = timezone.localtime(c.debut)
        jours_fr = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
        jours_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        # La date du créneau doit apparaître avec le jour en français
        self.assertContains(reponse, f"{jours_fr[local.weekday()]} {local.day} ")
        self.assertNotContains(reponse, jours_en[local.weekday()])


class NotePriveeTests(TestCase):
    def setUp(self):
        self.psy = utilisateur("psy@exemple.com", "psychiatre")
        self.autre_psy = utilisateur("psy2@exemple.com", "psychiatre")
        self.etu = utilisateur("etu@exemple.com")
        self.rdv = services.demander(self.etu, creneau(self.psy))
        services.confirmer(self.psy, self.rdv)

    def test_note_chiffree_dans_la_base(self):
        from django.db import connection
        services.enregistrer_note(self.psy, self.rdv, "Stress lié aux examens, revoir dans 2 semaines.")
        with connection.cursor() as curseur:
            curseur.execute("SELECT note_privee FROM rendezvous_rendezvous WHERE id = %s", [self.rdv.pk])
            brut = curseur.fetchone()[0]
        self.assertNotIn("examens", brut)            # illisible en base
        self.assertTrue(brut.startswith("gAAAA"))     # format Fernet
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.note_privee, "Stress lié aux examens, revoir dans 2 semaines.")

    def test_mauvaise_cle_ne_fait_pas_planter(self):
        from cryptography.fernet import Fernet
        from django.test import override_settings
        services.enregistrer_note(self.psy, self.rdv, "secret")
        with override_settings(FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode()):
            self.rdv.refresh_from_db()
            self.assertIn("illisible", self.rdv.note_privee)

    def test_acces_reserve_au_psychiatre_du_rdv(self):
        url = reverse("rendezvous:note", args=[self.rdv.pk])
        self.client.force_login(self.etu)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.autre_psy)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.psy)
        self.client.post(url, {"note": "  Première séance.  "})
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.note_privee, "Première séance.")

    def test_note_trop_longue_refusee(self):
        self.client.force_login(self.psy)
        reponse = self.client.post(reverse("rendezvous:note", args=[self.rdv.pk]), {"note": "x" * 5001})
        self.assertContains(reponse, "trop longue")
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.note_privee, "")

    def test_pas_de_note_sur_rdv_non_confirme(self):
        autre = services.demander(utilisateur("etu2@exemple.com"), creneau(self.psy, timedelta(days=9)))
        with self.assertRaises(services.RegleRendezVous):
            services.enregistrer_note(self.psy, autre, "x")

    def test_note_absente_de_l_admin(self):
        admin = Utilisateur.objects.create_superuser("admin@exemple.com", "admin@exemple.com", "souffle-calme-2026")
        services.enregistrer_note(self.psy, self.rdv, "contenu-tres-confidentiel")
        self.client.force_login(admin)
        reponse = self.client.get(reverse("admin:rendezvous_rendezvous_change", args=[self.rdv.pk]))
        self.assertEqual(reponse.status_code, 200)
        self.assertNotContains(reponse, "contenu-tres-confidentiel")
        self.assertNotContains(reponse, "note_privee")


class BlocageJourneeTests(TestCase):
    def setUp(self):
        self.psy = utilisateur("psy@exemple.com", "psychiatre")
        self.autre_psy = utilisateur("psy2@exemple.com", "psychiatre")
        self.etu = utilisateur("etu@exemple.com")
        services.generer_creneaux(self.psy, semaines=2)
        services.generer_creneaux(self.autre_psy, semaines=2)
        premier = Creneau.objects.filter(psychiatre=self.psy).last()  # dernier mardi : journée complète
        self.jour = timezone.localtime(premier.debut).date()
        self.du_jour = services.creneaux_du_jour(self.psy, self.jour)
        self.rdv = services.demander(self.etu, self.du_jour.first())

    def test_bloque_les_creneaux_libres_et_garde_les_rdv(self):
        nombre, restants = services.bloquer_journee(self.psy, self.jour)
        self.assertEqual(nombre, 11)                     # 12 créneaux - 1 déjà demandé
        self.assertEqual(restants, [self.rdv])           # le RDV n'est pas annulé en silence
        self.rdv.refresh_from_db()
        self.assertEqual(self.rdv.statut, "en_attente")
        self.assertFalse(services.creneaux_disponibles().filter(psychiatre=self.psy, pk__in=self.du_jour).exists())
        # Les créneaux de l'autre psychiatre ce jour-là ne sont pas touchés
        self.assertEqual(services.creneaux_du_jour(self.autre_psy, self.jour).filter(bloque=True).count(), 0)

    def test_rouvrir_la_journee(self):
        services.bloquer_journee(self.psy, self.jour)
        self.assertEqual(services.rouvrir_journee(self.psy, self.jour), 11)
        self.assertEqual(self.du_jour.filter(bloque=True).count(), 0)

    def test_vue_bloquer_et_rouvrir(self):
        self.client.force_login(self.psy)
        url = reverse("rendezvous:basculer_journee", args=[self.jour.isoformat()])
        reponse = self.client.post(url, {"action": "bloquer"}, follow=True)
        self.assertContains(reponse, "11 créneaux retirés")
        self.assertContains(reponse, "reste prévu ce jour-là")   # avertissement sur le RDV existant
        reponse = self.client.post(url, {"action": "rouvrir"}, follow=True)
        self.assertContains(reponse, "11 créneaux rouverts")

    def test_date_falsifiee_et_get_refuses(self):
        self.client.force_login(self.psy)
        self.assertEqual(self.client.post(reverse("rendezvous:basculer_journee", args=["pas-une-date"])).status_code, 404)
        self.assertEqual(self.client.get(reverse("rendezvous:basculer_journee", args=[self.jour.isoformat()])).status_code, 405)
        self.client.force_login(self.etu)
        self.assertEqual(self.client.post(reverse("rendezvous:basculer_journee", args=[self.jour.isoformat()])).status_code, 403)
