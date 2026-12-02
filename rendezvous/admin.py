"""Administration des créneaux, rendez-vous et notifications."""

from django.contrib import admin

from .models import Creneau, Notification, RendezVous


@admin.register(Creneau)
class CreneauAdmin(admin.ModelAdmin):
    list_display = ("debut", "psychiatre", "bloque")
    list_filter = ("psychiatre", "bloque")
    date_hierarchy = "debut"


@admin.register(RendezVous)
class RendezVousAdmin(admin.ModelAdmin):
    list_display = ("creneau", "etudiant", "statut", "cree_le")
    list_filter = ("statut",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("destinataire", "message", "lue", "cree_le")
