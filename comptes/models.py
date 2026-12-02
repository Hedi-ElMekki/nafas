"""
Modèle utilisateur de Nafas.

Django fournit déjà un utilisateur complet (identifiant, mot de passe haché,
nom, e-mail…) via `AbstractUser`. On l'étend pour ajouter :
- le rôle (étudiant ou psychiatre) qui contrôle l'accès aux pages ;
- la date à laquelle l'étudiant a donné son consentement.

Ce modèle doit exister avant la toute première migration : c'est pourquoi
il est créé dès l'initialisation du projet (paramètre AUTH_USER_MODEL).
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    class Role(models.TextChoices):
        ETUDIANT = "etudiant", "Étudiant"
        PSYCHIATRE = "psychiatre", "Psychiatre"

    # L'e-mail sert d'identifiant de contact : il doit être unique
    email = models.EmailField("adresse e-mail", unique=True)
    role = models.CharField(
        "rôle", max_length=20, choices=Role.choices, default=Role.ETUDIANT
    )
    consentement_le = models.DateTimeField(
        "consentement donné le", null=True, blank=True
    )

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"

    @property
    def est_etudiant(self):
        return self.role == self.Role.ETUDIANT

    @property
    def est_psychiatre(self):
        return self.role == self.Role.PSYCHIATRE

    def __str__(self):
        return self.get_full_name() or self.username
