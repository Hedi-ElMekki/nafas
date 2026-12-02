"""Routes des rendez-vous (préfixe : /rendez-vous/)."""

from django.urls import path

from . import views

app_name = "rendezvous"

urlpatterns = [
    # Étudiant
    path("", views.index, name="index"),
    path("<int:pk>/annuler/", views.annuler, name="annuler"),
    # Psychiatre
    path("creneaux/", views.creneaux, name="creneaux"),
    path("creneaux/<int:pk>/basculer/", views.basculer, name="basculer"),
    path("creneaux/jour/<str:jour>/", views.basculer_journee, name="basculer_journee"),
    path("demandes/", views.demandes, name="demandes"),
    path("<int:pk>/note/", views.note, name="note"),
    path("<int:pk>/confirmer/", views.repondre, {"decision": "confirmer"}, name="confirmer"),
    path("<int:pk>/refuser/", views.repondre, {"decision": "refuser"}, name="refuser"),
]
