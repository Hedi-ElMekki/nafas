"""
Tests de l'application comptes : inscription, connexion, rôles, pages.
Lancer avec : python manage.py test
"""

from django.test import TestCase
from django.urls import reverse

from .models import Utilisateur

DONNEES_VALIDES = {
    "first_name": "Amira",
    "last_name": "Ben Salah",
    "email": "Amira.Test@Exemple.com",
    "password": "souffle-calme-2026",
    "consentement": "on",
}


def creer(role="etudiant", email="etu@exemple.com"):
    return Utilisateur.objects.create_user(
        username=email, email=email, password="souffle-calme-2026",
        first_name="Test", last_name="Nafas", role=role,
    )


class InscriptionTests(TestCase):
    def test_inscription_cree_un_etudiant_connecte(self):
        reponse = self.client.post(reverse("comptes:inscription"), DONNEES_VALIDES)
        self.assertRedirects(reponse, reverse("comptes:tableau_de_bord"))
        u = Utilisateur.objects.get()
        self.assertEqual(u.email, "amira.test@exemple.com")       # normalisé en minuscules
        self.assertEqual(u.role, Utilisateur.Role.ETUDIANT)        # jamais psychiatre
        self.assertIsNotNone(u.consentement_le)
        self.assertNotEqual(u.password, DONNEES_VALIDES["password"])  # mot de passe haché
        self.assertTrue(u.password.startswith("pbkdf2_sha256$"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), u.pk)

    def test_role_impose_meme_si_envoye(self):
        # Un utilisateur malveillant ne peut pas s'inscrire comme psychiatre
        self.client.post(reverse("comptes:inscription"), {**DONNEES_VALIDES, "role": "psychiatre"})
        self.assertEqual(Utilisateur.objects.get().role, "etudiant")

    def test_consentement_obligatoire(self):
        donnees = {k: v for k, v in DONNEES_VALIDES.items() if k != "consentement"}
        reponse = self.client.post(reverse("comptes:inscription"), donnees)
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Coche cette case")
        self.assertFalse(Utilisateur.objects.exists())

    def test_mot_de_passe_faible_refuse_et_saisie_conservee(self):
        reponse = self.client.post(reverse("comptes:inscription"), {**DONNEES_VALIDES, "password": "12345678"})
        self.assertFalse(Utilisateur.objects.exists())
        self.assertContains(reponse, "is-invalid")
        self.assertContains(reponse, 'value="Amira"')  # la saisie n'est pas perdue
        self.assertContains(reponse, 'aria-invalid="true"')

    def test_email_deja_utilise_insensible_a_la_casse(self):
        creer(email="amira.test@exemple.com")
        reponse = self.client.post(reverse("comptes:inscription"), DONNEES_VALIDES)
        self.assertContains(reponse, "Un compte existe déjà")

    def test_champs_vides_messages_clairs(self):
        reponse = self.client.post(reverse("comptes:inscription"), {})
        for message in ("Indique ton prénom.", "Indique ton nom.", "Indique ton adresse e-mail.", "Choisis un mot de passe."):
            self.assertContains(reponse, message)
        self.assertNotContains(reponse, "invalide")


class ConnexionTests(TestCase):
    def test_connexion_par_email_majuscules(self):
        creer(email="etu@exemple.com")
        reponse = self.client.post(reverse("comptes:connexion"),
                                   {"username": "ETU@exemple.com", "password": "souffle-calme-2026"})
        self.assertRedirects(reponse, reverse("comptes:tableau_de_bord"))

    def test_mauvais_mot_de_passe(self):
        creer()
        reponse = self.client.post(reverse("comptes:connexion"),
                                   {"username": "etu@exemple.com", "password": "faux"})
        self.assertContains(reponse, "E-mail ou mot de passe incorrect")

    def test_deconnexion_en_post_uniquement(self):
        self.client.force_login(creer())
        self.assertEqual(self.client.get(reverse("comptes:deconnexion")).status_code, 405)
        self.client.post(reverse("comptes:deconnexion"))
        self.assertNotIn("_auth_user_id", self.client.session)


class AccesParRoleTests(TestCase):
    def test_visiteur_redirige_vers_connexion(self):
        for route in ("comptes:tableau_de_bord", "chatbot:conversation", "rendezvous:index", "planning:semaine"):
            reponse = self.client.get(reverse(route))
            self.assertEqual(reponse.status_code, 302, route)
            self.assertIn(reverse("comptes:connexion"), reponse["Location"])

    def test_etudiant_interdit_sur_pages_psychiatre(self):
        self.client.force_login(creer())
        self.assertEqual(self.client.get(reverse("rendezvous:creneaux")).status_code, 403)
        self.assertEqual(self.client.get(reverse("rendezvous:demandes")).status_code, 403)

    def test_psychiatre_interdit_sur_pages_etudiant(self):
        self.client.force_login(creer(role="psychiatre", email="psy@exemple.com"))
        self.assertEqual(self.client.get(reverse("chatbot:conversation")).status_code, 403)
        self.assertEqual(self.client.get(reverse("planning:semaine")).status_code, 403)

    def test_tableau_de_bord_et_menu_selon_role(self):
        self.client.force_login(creer())
        reponse = self.client.get(reverse("comptes:tableau_de_bord"))
        self.assertContains(reponse, "Parler à Galet")
        self.assertContains(reponse, 'aria-current="page"')
        self.client.force_login(creer(role="psychiatre", email="psy@exemple.com"))
        reponse = self.client.get(reverse("comptes:tableau_de_bord"))
        self.assertContains(reponse, "Demandes en attente")
        self.assertNotContains(reponse, "Planning")


class PagesPubliquesTests(TestCase):
    def test_pages_publiques(self):
        for route in ("comptes:accueil", "comptes:inscription", "comptes:connexion", "comptes:confidentialite"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200, route)


class NavigationActiveTests(TestCase):
    """Une seule entrée de menu active à la fois (régression trouvée à l'étape 3)."""

    def test_une_seule_entree_active_par_page_psychiatre(self):
        self.client.force_login(creer(role="psychiatre", email="psy@exemple.com"))
        for route, attendu in [("rendezvous:creneaux", "Créneaux"), ("rendezvous:demandes", "Rendez-vous"),
                               ("comptes:tableau_de_bord", "Accueil")]:
            menu = self.client.get(reverse(route)).context["menu"]
            actifs = [e["libelle"] for e in menu if e["actif"]]
            self.assertEqual(actifs, [attendu], route)
