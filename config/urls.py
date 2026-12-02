"""
Routes principales du projet : chaque application ajoutera ses propres
routes ici avec include() au fil des étapes.
"""

from django.contrib import admin
from django.urls import path

urlpatterns = [
    # Interface d'administration générée par Django
    path("admin/", admin.site.urls),
]
