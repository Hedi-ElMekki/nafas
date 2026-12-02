"""
Tests du chatbot : détection de crise, moteur à règles, chiffrement,
sécurité (XSS, isolation), effacement.
Lancer avec : python manage.py test chatbot
"""

from datetime import time, timedelta

from django.db import connection
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from comptes.models import Utilisateur
from planning.models import Cours, Examen

from . import config_crise, crise, moteur, regles
from .models import MessageChat


def etudiant(email="etu@exemple.com"):
    return Utilisateur.objects.create_user(username=email, email=email, password="souffle-calme-2026",
                                           first_name="Amira", last_name="Test")


class DetectionCriseTests(TestCase):
    def test_expressions_de_detresse_detectees(self):
        for texte in ["Je veux me suicider.", "J'ai envie d'en finir…", "j'ai plus envie de vivre",
                      "personne ne me regretterait", "I want to die", "nheb nmout", "N7EB NMOUT",
                      "نحب نموت", "أريد أن أموت", "Je pense à me faire du mal", "mettre fin à mes jours"]:
            self.assertIsNotNone(crise.detecter(texte), texte)

    def test_expressions_courantes_non_detectees(self):
        for texte in ["Mon examen me tue", "je vais mourir de rire", "Je suis stressé par le partiel",
                      "c'est normal ?", "je veux en finir avec ce TP"]:
            self.assertIsNone(crise.detecter(texte), texte)


@override_settings(CHATBOT_FOURNISSEURS=[])  # pas d'appel réseau : moteur à règles seul
class MoteurTests(TestCase):
    def setUp(self):
        self.etu = etudiant()

    def test_crise_reponse_fixe_et_numeros(self):
        _, reponse_galet, reponse = moteur.traiter(self.etu, "je veux mourir")
        self.assertEqual(reponse_galet.source, MessageChat.Source.CRISE)
        self.assertTrue(reponse.proposer_rdv)
        self.client.force_login(self.etu)
        page = self.client.get(reverse("chatbot:conversation"))
        for n in config_crise.NUMEROS_URGENCE:
            self.assertContains(page, f'href="tel:{n["numero"].replace(" ", "")}"')
        self.assertContains(page, "bloc-crise")

    def test_examen_avec_creneaux_libres_reels(self):
        aujourd_hui = timezone.localdate()
        # Premier jour de cours (lundi-samedi) dans les 3 prochains jours, quel que soit le jour du test
        demain = next(aujourd_hui + timedelta(days=n) for n in (1, 2, 3)
                      if (aujourd_hui + timedelta(days=n)).weekday() <= 5)
        Cours.objects.create(etudiant=self.etu, jour=demain.weekday(), heure_debut=time(8, 0),
                             heure_fin=time(12, 0), matiere="Linux")
        Examen.objects.create(etudiant=self.etu, matiere="Dev WEB", date=aujourd_hui + timedelta(days=4))
        reponse = regles.repondre(self.etu, "Mes examens approchent")
        self.assertIn("Ton examen de Dev WEB est dans 4 jours", reponse.texte)
        self.assertIn("de 12 h à 18 h", reponse.texte)   # le trou réel après le cours de demain

    def test_creneaux_passes_d_aujourd_hui_ignores(self):
        from unittest import mock
        aujourd_hui = timezone.localdate()
        if aujourd_hui.weekday() == 6:
            self.skipTest("Pas de cours le dimanche")
        Cours.objects.create(etudiant=self.etu, jour=aujourd_hui.weekday(), heure_debut=time(8, 0),
                             heure_fin=time(9, 0), matiere="Linux")
        quinze_heures = timezone.make_aware(timezone.datetime.combine(aujourd_hui, time(15, 5)))
        with mock.patch("django.utils.timezone.now", return_value=quinze_heures):
            libres = [l for l in regles.contexte_planning(self.etu)["libres"] if l["date"] == aujourd_hui]
        self.assertEqual([(l["debut"], l["fin"]) for l in libres], [(time(15, 15), time(18, 0))])

    def test_message_inconnu_reponse_honnete(self):
        self.assertIn("pas sûr de bien comprendre", regles.repondre(self.etu, "xyz").texte)

    def test_messages_chiffres_en_base(self):
        moteur.traiter(self.etu, "Je dors très mal en ce moment")
        with connection.cursor() as curseur:
            curseur.execute("SELECT contenu FROM chatbot_messagechat")
            bruts = [ligne[0] for ligne in curseur.fetchall()]
        self.assertEqual(len(bruts), 2)
        for brut in bruts:
            self.assertTrue(brut.startswith("gAAAA"))
            self.assertNotIn("dors", brut)
        self.assertEqual(MessageChat.objects.first().contenu, "Je dors très mal en ce moment")


@override_settings(CHATBOT_FOURNISSEURS=[])
class VuesChatTests(TestCase):
    def setUp(self):
        self.etu = etudiant()
        self.client.force_login(self.etu)
        self.url = reverse("chatbot:envoyer")

    def test_envoi_htmx_renvoie_les_deux_bulles(self):
        reponse = self.client.post(self.url, {"texte": "Bonjour"}, HTTP_HX_REQUEST="true")
        self.assertContains(reponse, "msg-moi")
        self.assertContains(reponse, "Qu&#x27;est-ce qui te pèse")
        self.assertContains(reponse, 'hx-swap-oob="true"')

    def test_envoi_sans_javascript(self):
        reponse = self.client.post(self.url, {"texte": "Bonjour"})
        self.assertRedirects(reponse, reverse("chatbot:conversation"))
        self.assertEqual(MessageChat.objects.count(), 2)

    def test_html_echappe(self):
        reponse = self.client.post(self.url, {"texte": "<script>alert(1)</script>"}, HTTP_HX_REQUEST="true")
        self.assertNotContains(reponse, "<script>alert(1)</script>")
        self.assertContains(reponse, "&lt;script&gt;")

    def test_message_vide_ou_trop_long(self):
        reponse = self.client.post(self.url, {"texte": "   "}, HTTP_HX_REQUEST="true")
        self.assertContains(reponse, "Écris un message")
        reponse = self.client.post(self.url, {"texte": "a" * 1001}, HTTP_HX_REQUEST="true")
        self.assertContains(reponse, "trop long")
        self.assertFalse(MessageChat.objects.exists())

    def test_isolation_et_effacement(self):
        moteur.traiter(self.etu, "message-de-amira")
        autre = etudiant("autre@exemple.com")
        moteur.traiter(autre, "message-de-l-autre")
        page = self.client.get(reverse("chatbot:conversation"))
        self.assertContains(page, "message-de-amira")
        self.assertNotContains(page, "message-de-l-autre")
        self.assertContains(self.client.get(reverse("chatbot:effacer")), "Garder la conversation")
        self.client.post(reverse("chatbot:effacer"))
        self.assertFalse(MessageChat.objects.filter(etudiant=self.etu).exists())
        self.assertEqual(MessageChat.objects.filter(etudiant=autre).count(), 2)   # l'autre n'est pas touché

    def test_psychiatre_et_get_interdits(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        psy = Utilisateur.objects.create_user(username="psy@exemple.com", email="psy@exemple.com",
                                              password="souffle-calme-2026", role="psychiatre")
        self.client.force_login(psy)
        self.assertEqual(self.client.get(reverse("chatbot:conversation")).status_code, 403)


# --- IA (appels réseau simulés avec mock : aucun vrai appel pendant les tests) --------------

FOURNISSEURS_TEST = [
    {"nom": "groq", "cle": "cle-groq", "url": "https://groq.test", "modele": "modele-groq"},
    {"nom": "gemini", "cle": "cle-gemini", "url": "https://gemini.test", "modele": "modele-gemini"},
]


def reponse_api(texte):
    return mock.Mock(choices=[mock.Mock(message=mock.Mock(content=texte))])


@override_settings(CHATBOT_FOURNISSEURS=FOURNISSEURS_TEST)
class IATests(TestCase):
    def setUp(self):
        self.etu = etudiant()   # Amira Test, etu@exemple.com

    @mock.patch("chatbot.ia.OpenAI")
    def test_reponse_ia_et_aucune_donnee_d_identite_envoyee(self, OpenAI):
        OpenAI.return_value.chat.completions.create.return_value = reponse_api("Je t'entends. On respire ?")
        moteur.traiter(self.etu, "Bonjour")                 # réponse de bienvenue dans l'historique
        _, galet, _ = moteur.traiter(self.etu, "je stresse pour lundi")
        self.assertEqual(galet.source, MessageChat.Source.IA)
        self.assertEqual(galet.contenu, "Je t'entends. On respire ?")
        envoye = str(OpenAI.return_value.chat.completions.create.call_args.kwargs["messages"])
        for interdit in ("Amira", "etu@exemple.com", "Test"):
            self.assertNotIn(interdit, envoye)
        self.assertIn("je stresse pour lundi", envoye)       # le message courant est bien transmis

    @mock.patch("chatbot.ia.OpenAI")
    def test_bascule_vers_gemini_puis_vers_les_regles(self, OpenAI):
        create = OpenAI.return_value.chat.completions.create
        create.side_effect = [TimeoutError(), reponse_api("Réponse de Gemini")]
        _, galet, _ = moteur.traiter(self.etu, "je stresse")
        self.assertEqual(galet.contenu, "Réponse de Gemini")
        self.assertEqual([c.kwargs["base_url"] for c in OpenAI.call_args_list], ["https://groq.test", "https://gemini.test"])
        create.side_effect = ConnectionError()               # plus d'Internet : les deux échouent
        _, galet, _ = moteur.traiter(self.etu, "je dors mal")
        self.assertEqual(galet.source, MessageChat.Source.REGLES)
        self.assertIn("Mal dormir", galet.contenu)

    @mock.patch("chatbot.ia.OpenAI")
    def test_crise_n_appelle_jamais_l_ia(self, OpenAI):
        _, galet, _ = moteur.traiter(self.etu, "je veux mourir")
        OpenAI.assert_not_called()
        self.assertEqual(galet.source, MessageChat.Source.CRISE)

    @mock.patch("chatbot.ia.OpenAI")
    def test_marqueur_rdv_et_markdown_nettoyes(self, OpenAI):
        OpenAI.return_value.chat.completions.create.return_value = reponse_api(
            "**Ce que tu vis compte.**\n- Parles-en au psychiatre. [RDV]")
        _, galet, reponse = moteur.traiter(self.etu, "ça ne va pas depuis des semaines")
        self.assertTrue(reponse.proposer_rdv)
        self.assertEqual(galet.contenu, "Ce que tu vis compte.\nParles-en au psychiatre.")

    @override_settings(CHATBOT_FOURNISSEURS=[{"nom": "groq", "cle": "", "url": "x", "modele": "m"}])
    @mock.patch("chatbot.ia.OpenAI")
    def test_sans_cle_pas_d_appel(self, OpenAI):
        _, galet, _ = moteur.traiter(self.etu, "je stresse")
        OpenAI.assert_not_called()
        self.assertEqual(galet.source, MessageChat.Source.REGLES)
