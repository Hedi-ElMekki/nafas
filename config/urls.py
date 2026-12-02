"""
Routes principales du projet : chaque application déclare ses propres
routes dans son fichier urls.py, incluses ici avec un préfixe.
"""

from django.contrib import admin
from django.templatetags.static import static
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),                    # administration Django
    path("", include("comptes.urls")),                  # accueil, comptes
    path("parler/", include("chatbot.urls")),           # chatbot
    path("rendez-vous/", include("rendezvous.urls")),   # rendez-vous
    path("planning/", include("planning.urls")),        # emploi du temps, examens
    # Certains navigateurs demandent /favicon.ico à la racine du site
    path("favicon.ico", RedirectView.as_view(url=static("nafas/img/favicon.ico"), permanent=True)),
]
