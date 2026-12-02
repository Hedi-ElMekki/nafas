"""
Chef d'orchestre du chatbot : décide QUI répond à un message.

    message de l'étudiant
          │
          ├── 1. détection de crise (règles) ──> oui : message de crise fixe (aucune IA)
          │
          ├── 2. IA (Groq, puis Gemini)       ──> étape 6
          │
          └── 3. moteur à règles              ──> toujours disponible, hors ligne

Les deux messages (étudiant et Galet) sont enregistrés, chiffrés.
"""

from . import crise, regles
from .models import MessageChat

LONGUEUR_MAX = 1000


def traiter(etudiant, texte):
    """Enregistre le message, produit la réponse, renvoie (message_etudiant, message_galet, reponse)."""
    est_crise = crise.detecter(texte) is not None
    message = MessageChat.objects.create(
        etudiant=etudiant, auteur=MessageChat.Auteur.ETUDIANT, contenu=texte, crise=est_crise
    )

    if est_crise:
        reponse = regles.Reponse(
            "Ce que tu traverses a l'air très difficile, et tu n'as pas à le vivre seul·e. "
            "Parle à quelqu'un maintenant : les numéros ci-dessous sont gratuits et disponibles.",
            proposer_rdv=True,
        )
        source = MessageChat.Source.CRISE
    else:
        reponse = regles.repondre(etudiant, texte)
        source = MessageChat.Source.REGLES

    reponse_galet = MessageChat.objects.create(
        etudiant=etudiant, auteur=MessageChat.Auteur.GALET, contenu=reponse.texte,
        source=source, crise=est_crise,
    )
    return message, reponse_galet, reponse
