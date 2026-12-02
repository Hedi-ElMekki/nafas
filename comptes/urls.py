"""Routes de l'application comptes (préfixe : aucun)."""

from django.urls import path

from . import views

app_name = "comptes"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("inscription/", views.inscription, name="inscription"),
    path("connexion/", views.Connexion.as_view(), name="connexion"),
    path("deconnexion/", views.Deconnexion.as_view(), name="deconnexion"),
    path("tableau-de-bord/", views.tableau_de_bord, name="tableau_de_bord"),
    path("confidentialite/", views.confidentialite, name="confidentialite"),
    path("compte/", views.compte, name="compte"),
    path("compte/supprimer/", views.supprimer_compte, name="supprimer_compte"),
]
