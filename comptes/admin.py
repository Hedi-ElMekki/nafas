"""
Interface d'administration des comptes (/admin/).

On réutilise l'admin utilisateur de Django (gestion sécurisée des mots de
passe) en y ajoutant le rôle et la date de consentement.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("Nafas", {"fields": ("role", "consentement_le")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Nafas", {"fields": ("email", "first_name", "last_name", "role")}),
    )
