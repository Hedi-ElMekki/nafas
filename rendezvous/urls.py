"""Routes des rendez-vous (préfixe : /rendez-vous/)."""

from django.urls import path

from . import views

app_name = "rendezvous"

urlpatterns = [
    path("", views.index, name="index"),
    path("creneaux/", views.creneaux, name="creneaux"),
    path("demandes/", views.demandes, name="demandes"),
]
