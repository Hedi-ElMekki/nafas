"""
Réponses de Galet par intelligence artificielle (LLM).

- Fournisseurs essayés dans l'ordre : Groq, puis Gemini (settings.CHATBOT_FOURNISSEURS).
  Tous deux acceptent le format de l'API OpenAI : un seul code, le fournisseur
  se choisit dans .env.
- Si aucun ne répond (pas de clé, pas d'Internet, quota, délai dépassé), on
  renvoie None et le moteur à règles prend le relais.
- Données envoyées : la date, le planning (matières, horaires), les derniers
  messages. JAMAIS le nom, l'e-mail ni aucun identifiant de l'étudiant.
"""

import logging
import re

from django.conf import settings
from django.utils import timezone
from django.utils.formats import date_format
from openai import OpenAI

from .models import MessageChat
from .regles import contexte_planning, heure

journal = logging.getLogger(__name__)

NB_MESSAGES_CONTEXTE = 10
MARQUEUR_RDV = "[RDV]"

CONSIGNE = """Tu es Galet, l'assistant de bien-être de Nafas, une application pour les étudiants \
de l'ISTMT (Tunis). Tu aides à gérer le stress, le sommeil, les révisions et l'organisation.

Règles absolues :
- Tu es un assistant automatique, pas un professionnel de santé. Tu ne poses JAMAIS de diagnostic, \
ne cites JAMAIS de médicament ni de dosage, ne prescris rien.
- Si l'étudiant évoque une souffrance qui dure, un mal-être important ou demande de l'aide \
professionnelle, encourage-le à consulter le psychiatre de l'institut (le mardi, 8 h-14 h, sans motif \
à donner) et termine ta réponse par le marqueur exact [RDV].
- Si tu perçois un danger immédiat, invite à appeler le 190 (SAMU) et termine par [RDV].
- Ne demande jamais d'informations personnelles (nom, adresse, numéro).

Style :
- Tutoiement, ton chaleureux et calme, comme un ami posé. Valide d'abord l'émotion, puis propose.
- Réponses courtes : 2 à 4 phrases, 80 mots au maximum. Texte brut, sans markdown, sans listes à puces.
- Ne cite jamais plus de DEUX créneaux libres : choisis les plus utiles (par exemple avant l'examen concerné).
- Réponds ENTIÈREMENT dans la langue du dernier message de l'étudiant (français, anglais ou arabe ; en français si c'est de la derja écrite en lettres latines), sans jamais mélanger deux langues dans une phrase.
- Pour les révisions et l'organisation, appuie-toi UNIQUEMENT sur le planning fourni ci-dessous : \
propose des créneaux libres réels, avec le jour et l'heure. N'invente aucun cours ni examen."""


def resume_planning(etudiant):
    """Planning de l'étudiant en texte, pour le contexte de l'IA (sans données d'identité)."""
    ctx = contexte_planning(etudiant)
    lignes = [f"Aujourd'hui : {date_format(timezone.localtime(), 'l j F Y, H:i')}."]
    if ctx["examens"]:
        lignes.append("Examens à venir : " + " ; ".join(
            f"{e['matiere']} le {date_format(e['date'], 'l j F')} (dans {e['dans']} jours)" for e in ctx["examens"]
        ) + ".")
    else:
        lignes.append("Aucun examen enregistré.")
    if ctx["libres"]:
        lignes.append("Créneaux libres des 7 prochains jours : " + " ; ".join(
            f"{date_format(l['date'], 'l j F')} {heure(l['debut'])}-{heure(l['fin'])}" for l in ctx["libres"][:12]
        ) + ".")
    elif not ctx["a_des_cours"]:
        lignes.append("L'étudiant n'a pas encore saisi son emploi du temps (onglet Planning).")
    return "\n".join(lignes)


def historique(etudiant):
    """Derniers échanges, au format attendu par l'API (rôles user / assistant)."""
    derniers = MessageChat.objects.filter(etudiant=etudiant).order_by("-cree_le", "-pk")[:NB_MESSAGES_CONTEXTE]
    return [
        {"role": "user" if m.auteur == MessageChat.Auteur.ETUDIANT else "assistant", "content": m.contenu}
        for m in reversed(derniers)
    ]


def nettoyer(texte):
    """Retire le markdown éventuel (gras, titres, puces) : l'affichage est en texte brut."""
    texte = re.sub(r"\*\*(.+?)\*\*", r"\1", texte)
    texte = re.sub(r"^\s*(#+|[-*•])\s+", "", texte, flags=re.MULTILINE)
    return texte.strip()


def repondre(etudiant):
    """Renvoie (texte, proposer_rdv, nom_du_fournisseur) ou None si aucune IA n'a répondu.
    Le dernier message de l'étudiant doit déjà être enregistré (il fait partie de l'historique)."""
    messages = [
        {"role": "system", "content": CONSIGNE + "\n\nPlanning de l'étudiant :\n" + resume_planning(etudiant)},
        *historique(etudiant),
    ]
    for fournisseur in settings.CHATBOT_FOURNISSEURS:
        if not (fournisseur["cle"] and fournisseur["modele"]):
            continue
        try:
            client = OpenAI(api_key=fournisseur["cle"], base_url=fournisseur["url"],
                            timeout=settings.CHATBOT_DELAI_SECONDES, max_retries=0)
            options = {"reasoning_effort": "low"} if "gpt-oss" in fournisseur["modele"] else {}
            resultat = client.chat.completions.create(
                model=fournisseur["modele"], messages=messages, max_tokens=700, temperature=0.6, **options
            )
            texte = (resultat.choices[0].message.content or "").strip()
            if not texte:
                raise ValueError("réponse vide")
        except Exception as erreur:
            # On journalise le type d'erreur, jamais le contenu des messages
            journal.warning("IA %s indisponible : %s", fournisseur["nom"], type(erreur).__name__)
            continue
        proposer_rdv = MARQUEUR_RDV in texte
        return nettoyer(texte.replace(MARQUEUR_RDV, "")), proposer_rdv, fournisseur["nom"]
    return None
