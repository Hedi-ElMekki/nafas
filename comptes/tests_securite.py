"""
Tests de sécurité transverses (étape 7) :
- blocage après plusieurs échecs de connexion ;
- suppression du compte et de toutes les données ;
- AUDIT AUTOMATIQUE de toutes les routes : aucune page privée sans connexion
  ni avec le mauvais rôle.
Lancer avec : python manage.py test comptes
"""

from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from django.utils import timezone

from chatbot import moteur
from chatbot.models import MessageChat
from planning.models import Cours, Examen
from rendezvous import services
from rendezvous.models import Creneau, Notification, RendezVous

from . import limitation
from .models import Utilisateur

MDP = "souffle-calme-2026"


def creer(email, role="etudiant"):
    return Utilisateur.objects.create_user(username=email, email=email, password=MDP,
                                           first_name="Test", last_name="Nafas", role=role)


class BlocageConnexionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.etu = creer("etu@exemple.com")
        self.url = reverse("comptes:connexion")

    def tentative(self, mdp):
        return self.client.post(self.url, {"username": "etu@exemple.com", "password": mdp})

    def test_avertissement_puis_blocage_apres_5_echecs(self):
        for _ in range(3):
            self.tentative("faux")
        self.assertContains(self.tentative("faux"), "Encore 1 essai avant un blocage")
        self.tentative("faux")                                   # 5e échec
        reponse = self.tentative(MDP)                            # même le BON mot de passe est refusé
        self.assertContains(reponse, "Trop de tentatives")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_reussite_remet_le_compteur_a_zero(self):
        for _ in range(4):
            self.tentative("faux")
        self.assertRedirects(self.tentative(MDP), reverse("comptes:tableau_de_bord"))
        self.assertFalse(limitation.est_bloque("etu@exemple.com"))
        self.client.logout()
        self.assertContains(self.tentative("faux"), "E-mail ou mot de passe incorrect")  # compteur reparti de 0

    def test_blocage_par_compte_insensible_a_la_casse(self):
        for _ in range(5):
            self.client.post(self.url, {"username": "ETU@exemple.com", "password": "faux"})
        self.assertTrue(limitation.est_bloque("etu@exemple.com"))


@override_settings(CHATBOT_FOURNISSEURS=[])
class SuppressionCompteTests(TestCase):
    def setUp(self):
        self.psy = creer("psy@exemple.com", "psychiatre")
        self.etu = creer("etu@exemple.com")
        self.autre = creer("autre@exemple.com")
        debut = timezone.now() + timedelta(days=5)
        self.c = Creneau.objects.create(psychiatre=self.psy, debut=debut, fin=debut + timedelta(minutes=30))
        services.demander(self.etu, self.c)
        Cours.objects.create(etudiant=self.etu, jour=0, heure_debut="08:00", heure_fin="09:00", matiere="X")
        Examen.objects.create(etudiant=self.etu, matiere="X", date=timezone.localdate())
        moteur.traiter(self.etu, "bonjour")
        moteur.traiter(self.autre, "bonjour")
        self.client.force_login(self.etu)
        self.url = reverse("comptes:supprimer_compte")

    def test_mauvaise_confirmation_ne_supprime_rien(self):
        reponse = self.client.post(self.url, {"email": "autre@exemple.com", "password": MDP})
        self.assertContains(reponse, "ne correspond pas")
        reponse = self.client.post(self.url, {"email": "etu@exemple.com", "password": "faux"})
        self.assertContains(reponse, "Mot de passe incorrect")
        self.assertTrue(Utilisateur.objects.filter(pk=self.etu.pk).exists())

    def test_suppression_complete_et_psychiatre_prevenu(self):
        reponse = self.client.post(self.url, {"email": "ETU@exemple.com", "password": MDP}, follow=True)
        self.assertContains(reponse, "toutes tes données ont été supprimés")
        self.assertFalse(Utilisateur.objects.filter(email="etu@exemple.com").exists())
        self.assertNotIn("_auth_user_id", self.client.session)
        for modele in (Cours, Examen, MessageChat, RendezVous):
            self.assertFalse(modele.objects.filter(etudiant_id=self.etu.pk).exists(), modele.__name__)
        self.assertEqual(MessageChat.objects.filter(etudiant=self.autre).count(), 2)   # les autres intacts
        self.assertIn(self.c, services.creneaux_disponibles())                         # créneau libéré
        self.assertTrue(Notification.objects.filter(destinataire=self.psy, message__contains="supprimé son compte").exists())

    def test_psychiatre_ne_peut_pas_supprimer_par_cette_page(self):
        self.client.force_login(self.psy)
        self.assertEqual(self.client.get(self.url).status_code, 403)


def toutes_les_routes(resolveur=None, prefixe=""):
    """Liste (nom complet, motif) de toutes les routes du projet, hors admin."""
    resolveur = resolveur or get_resolver()
    for motif in resolveur.url_patterns:
        if isinstance(motif, URLResolver):
            if motif.namespace == "admin":
                continue
            yield from toutes_les_routes(motif, f"{prefixe}{motif.namespace}:" if motif.namespace else prefixe)
        elif isinstance(motif, URLPattern) and motif.name:
            yield f"{prefixe}{motif.name}", motif


def construire_url(nom, motif):
    valeurs = {"pk": 1, "jour": "2026-12-08"}
    arguments = {k: valeurs[k] for k in motif.pattern.regex.groupindex}
    return reverse(nom, kwargs=arguments)


PUBLIQUES = {"comptes:accueil", "comptes:inscription", "comptes:connexion", "comptes:confidentialite"}
COMMUNES = {"comptes:deconnexion", "comptes:tableau_de_bord", "comptes:compte", "rendezvous:annuler"}


class AuditDesRoutesTests(TestCase):
    """Parcourt AUTOMATIQUEMENT toutes les routes : une nouvelle page non protégée
    ferait échouer ce test, même si on oublie d'écrire un test pour elle."""

    def test_aucune_page_privee_sans_connexion(self):
        for nom, motif in toutes_les_routes():
            if nom in PUBLIQUES:
                continue
            url = construire_url(nom, motif)
            for methode in (self.client.get, self.client.post):
                code = methode(url).status_code
                self.assertIn(code, (302, 405), f"{nom} accessible sans connexion ({methode.__name__} → {code})")

    def test_aucune_page_d_un_autre_role(self):
        routes = [(n, m) for n, m in toutes_les_routes() if n not in PUBLIQUES | COMMUNES]
        self.assertGreater(len(routes), 10)
        for role in ("etudiant", "psychiatre"):
            self.client.force_login(creer(f"{role}@exemple.com", role))
            for nom, motif in routes:
                reserve_au_psy = nom in {"rendezvous:creneaux", "rendezvous:basculer", "rendezvous:basculer_journee",
                                         "rendezvous:demandes", "rendezvous:confirmer", "rendezvous:refuser",
                                         "rendezvous:note"}
                if (role == "psychiatre") == reserve_au_psy:
                    continue   # route de son propre rôle
                code = self.client.get(construire_url(nom, motif)).status_code
                self.assertIn(code, (403, 405), f"{nom} accessible au rôle {role} (→ {code})")


class EnTetesSecuriteTests(TestCase):
    def test_en_tetes_de_securite(self):
        reponse = self.client.get(reverse("comptes:accueil"))
        self.assertEqual(reponse["X-Frame-Options"], "DENY")
        self.assertEqual(reponse["X-Content-Type-Options"], "nosniff")
        self.assertEqual(reponse["Referrer-Policy"], "same-origin")

    def test_page_404_personnalisee(self):
        with self.settings(DEBUG=False):
            reponse = self.client.get("/page-qui-n-existe-pas/")
        self.assertEqual(reponse.status_code, 404)
        self.assertContains(reponse, "Cette page n'existe pas", status_code=404)

    def test_csrf_manquant_page_lisible(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        reponse = client.post(reverse("comptes:connexion"), {"username": "a@b.c", "password": "x"})
        self.assertEqual(reponse.status_code, 403)
        self.assertContains(reponse, "La page a expiré", status_code=403)


class DonneesDemoTests(TestCase):
    def test_commande_relancable_et_sans_effet_sur_les_autres_comptes(self):
        from django.core.management import call_command
        reel = creer("vrai.etudiant@exemple.com")
        call_command("charger_demo", stdout=open("/dev/null", "w"))
        call_command("charger_demo", stdout=open("/dev/null", "w"))   # 2e fois : pas de doublon ni d'erreur
        self.assertEqual(Utilisateur.objects.filter(email__endswith="@nafas.test").count(), 5)
        self.assertTrue(Utilisateur.objects.filter(pk=reel.pk).exists())
        amira = Utilisateur.objects.get(email="etudiant@nafas.test")
        self.assertEqual(amira.cours.count(), 18)
        self.assertEqual(RendezVous.objects.filter(statut="en_attente").count(), 1)
        self.assertTrue(self.client.login(username="etudiant@nafas.test", password="Nafas-demo-2026"))
