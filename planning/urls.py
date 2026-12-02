"""Routes du planning (préfixe : /planning/)."""

from django.urls import path

from . import views

app_name = "planning"

urlpatterns = [
    path("", views.semaine, name="semaine"),
    path("cours/ajouter/", views.cours_formulaire, name="cours_ajouter"),
    path("cours/<int:pk>/modifier/", views.cours_formulaire, name="cours_modifier"),
    path("cours/<int:pk>/supprimer/", views.supprimer, {"modele": "cours"}, name="cours_supprimer"),
    path("examens/ajouter/", views.examen_formulaire, name="examen_ajouter"),
    path("examens/<int:pk>/modifier/", views.examen_formulaire, name="examen_modifier"),
    path("examens/<int:pk>/supprimer/", views.supprimer, {"modele": "examen"}, name="examen_supprimer"),
]
