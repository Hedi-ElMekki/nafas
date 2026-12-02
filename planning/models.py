"""
Modèles du planning de l'étudiant.

- Cours : un cours qui revient chaque semaine (jour + heures).
- Examen : une épreuve à une date précise.

Ces données servent à afficher la grille de la semaine et, à l'étape 5, à
donner au chatbot le contexte nécessaire pour des conseils personnalisés.
"""

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Cours(models.Model):
    class Jour(models.IntegerChoices):
        LUNDI = 0, "Lundi"
        MARDI = 1, "Mardi"
        MERCREDI = 2, "Mercredi"
        JEUDI = 3, "Jeudi"
        VENDREDI = 4, "Vendredi"
        SAMEDI = 5, "Samedi"

    etudiant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cours")
    jour = models.PositiveSmallIntegerField(choices=Jour.choices)
    heure_debut = models.TimeField("heure de début")
    heure_fin = models.TimeField("heure de fin")
    matiere = models.CharField("matière", max_length=100)
    salle = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["jour", "heure_debut"]
        verbose_name_plural = "cours"
        constraints = [
            # Double sécurité : la base refuse aussi une fin avant le début
            models.CheckConstraint(condition=Q(heure_fin__gt=F("heure_debut")), name="cours_fin_apres_debut"),
        ]

    def __str__(self):
        return f"{self.get_jour_display()} {self.heure_debut:%H:%M}-{self.heure_fin:%H:%M} {self.matiere}"

    @property
    def duree_minutes(self):
        return (self.heure_fin.hour * 60 + self.heure_fin.minute) - (self.heure_debut.hour * 60 + self.heure_debut.minute)


class Examen(models.Model):
    etudiant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="examens")
    matiere = models.CharField("matière", max_length=100)
    date = models.DateField()
    heure = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["date", "heure"]

    def __str__(self):
        return f"{self.date:%d/%m/%Y} {self.matiere}"
