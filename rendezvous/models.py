"""
Modèles de l'application rendezvous.

- Creneau : une plage de 30 min proposée par un psychiatre (le mardi, 8 h-14 h).
- RendezVous : la demande d'un étudiant sur un créneau, avec son statut.
- Notification : message affiché dans l'application quand un RDV change.

Le cycle de vie d'un rendez-vous :
    en_attente ──(psychiatre)──> confirme
         │                          │
         ├──(psychiatre)──> refuse  │
         └──────(étudiant ou psychiatre, avant l'heure)──> annule
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from comptes.chiffrement import ChampChiffre


class Creneau(models.Model):
    psychiatre = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="creneaux",
        limit_choices_to={"role": "psychiatre"},
    )
    debut = models.DateTimeField("début")
    fin = models.DateTimeField("fin")
    bloque = models.BooleanField("bloqué", default=False,
                                 help_text="Absence, jour férié : le créneau n'est plus proposé.")

    class Meta:
        ordering = ["debut"]
        verbose_name = "créneau"
        constraints = [
            # Un psychiatre ne peut pas avoir deux créneaux qui commencent à la même heure
            models.UniqueConstraint(fields=["psychiatre", "debut"], name="creneau_unique_par_psychiatre"),
            models.CheckConstraint(condition=Q(fin__gt=models.F("debut")), name="creneau_fin_apres_debut"),
        ]

    def __str__(self):
        local = timezone.localtime(self.debut)
        return f"{local:%d/%m/%Y %H:%M} — {self.psychiatre}"

    @property
    def est_passe(self):
        return self.debut <= timezone.now()

    def rdv_actif(self):
        """Le rendez-vous en attente ou confirmé sur ce créneau, s'il existe."""
        return self.rendezvous.filter(statut__in=RendezVous.STATUTS_ACTIFS).first()


class RendezVous(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente"
        CONFIRME = "confirme", "Confirmé"
        REFUSE = "refuse", "Refusé"
        ANNULE = "annule", "Annulé"

    # Statuts qui « occupent » le créneau
    STATUTS_ACTIFS = [Statut.EN_ATTENTE, Statut.CONFIRME]

    etudiant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="rendezvous",
        limit_choices_to={"role": "etudiant"},
    )
    creneau = models.ForeignKey(Creneau, on_delete=models.CASCADE, related_name="rendezvous")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    # Notes du psychiatre : chiffrées en base, visibles par lui seul
    note_privee = ChampChiffre("note privée", blank=True, default="")
    cree_le = models.DateTimeField("créé le", auto_now_add=True)
    modifie_le = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        ordering = ["creneau__debut"]
        verbose_name = "rendez-vous"
        verbose_name_plural = "rendez-vous"
        constraints = [
            # Garantie au niveau de la base : jamais deux RDV actifs sur le même créneau,
            # même si deux étudiants cliquent au même moment.
            models.UniqueConstraint(
                fields=["creneau"], condition=Q(statut__in=["en_attente", "confirme"]),
                name="un_seul_rdv_actif_par_creneau",
            ),
        ]

    def __str__(self):
        return f"{self.etudiant} — {self.creneau} ({self.get_statut_display()})"

    @property
    def est_actif(self):
        return self.statut in self.STATUTS_ACTIFS

    @property
    def peut_etre_annule(self):
        return self.est_actif and not self.creneau.est_passe


class Notification(models.Model):
    destinataire = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    message = models.CharField(max_length=255)
    lue = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return self.message
