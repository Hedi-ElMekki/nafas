"""
Messages échangés entre un étudiant et Galet (le chatbot).

Le contenu est CHIFFRÉ en base (ChampChiffre). L'étudiant peut effacer tout
son historique ; le psychiatre et l'administrateur n'y ont pas accès.
"""

from django.conf import settings
from django.db import models

from comptes.chiffrement import ChampChiffre


class MessageChat(models.Model):
    class Auteur(models.TextChoices):
        ETUDIANT = "etudiant", "Étudiant"
        GALET = "galet", "Galet"

    class Source(models.TextChoices):
        """D'où vient la réponse de Galet (utile pour la démo et le débogage)."""
        IA = "ia", "Intelligence artificielle"
        REGLES = "regles", "Moteur à règles"
        CRISE = "crise", "Protocole de crise"

    etudiant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages_chat")
    auteur = models.CharField(max_length=10, choices=Auteur.choices)
    contenu = ChampChiffre()
    source = models.CharField(max_length=10, choices=Source.choices, blank=True)
    crise = models.BooleanField("crise détectée", default=False)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "pk"]
        verbose_name = "message"

    def __str__(self):
        # Jamais le contenu : il ne doit pas apparaître dans les journaux
        return f"Message {self.pk} ({self.get_auteur_display()})"
