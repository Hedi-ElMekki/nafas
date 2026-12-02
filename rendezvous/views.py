"""Vues des rendez-vous (provisoires : développées à l'étape 2)."""

from django.shortcuts import render

from comptes.decorateurs import role_requis


@role_requis("etudiant")
def index(request):
    return render(request, "bientot.html", {"titre": "Mes rendez-vous"})


@role_requis("psychiatre")
def creneaux(request):
    return render(request, "bientot.html", {"titre": "Mes créneaux"})


@role_requis("psychiatre")
def demandes(request):
    return render(request, "bientot.html", {"titre": "Demandes de rendez-vous"})
