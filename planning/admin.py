"""Administration du planning."""

from django.contrib import admin

from .models import Cours, Examen


@admin.register(Cours)
class CoursAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "jour", "heure_debut", "heure_fin", "matiere", "salle")
    list_filter = ("jour",)


@admin.register(Examen)
class ExamenAdmin(admin.ModelAdmin):
    list_display = ("etudiant", "matiere", "date", "heure")
