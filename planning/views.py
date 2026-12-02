"""Vues du planning (provisoires : développées à l'étape 4)."""

from django.shortcuts import render

from comptes.decorateurs import role_requis


@role_requis("etudiant")
def semaine(request):
    return render(request, "bientot.html", {"titre": "Mon planning"})
