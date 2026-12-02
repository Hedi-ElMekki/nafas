"""
Chef d'orchestre du chatbot : décide QUI répond à un message.

    message de l'étudiant
          │
          ├── 1. détection de crise (règles) ──> oui : message de crise fixe (aucune IA)
          │
          ├── 2. IA (Groq, puis Gemini)       ──> si une IA répond
          │
          └── 3. moteur à règles              ──> toujours disponible, hors ligne

Les deux messages (étudiant et Galet) sont enregistrés, chiffrés.
"""

from . import crise, ia, regles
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
        resultat_ia = ia.repondre(etudiant)
        if resultat_ia:
            texte_ia, proposer_rdv, _ = resultat_ia
            # Suggestions de relance : celles du thème détecté par les règles
            suggestions = regles.repondre(etudiant, texte).suggestions
            reponse = regles.Reponse(texte_ia, suggestions, proposer_rdv)
            source = MessageChat.Source.IA
        else:
            # Repli automatique : aucune IA disponible (hors ligne, quota, pas de clé…)
            reponse = regles.repondre(etudiant, texte)
            source = MessageChat.Source.REGLES

    reponse_galet = MessageChat.objects.create(
        etudiant=etudiant, auteur=MessageChat.Auteur.GALET, contenu=reponse.texte,
        source=source, crise=est_crise,
    )
    return message, reponse_galet, reponse
