"""
Routes principales du projet : chaque application déclare ses propres
routes dans son fichier urls.py, incluses ici avec un préfixe.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),                    # administration Django
    path("", include("comptes.urls")),                  # accueil, comptes
    path("parler/", include("chatbot.urls")),           # chatbot
    path("rendez-vous/", include("rendezvous.urls")),   # rendez-vous
    path("planning/", include("planning.urls")),        # emploi du temps, examens
]
