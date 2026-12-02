"""Vues du chatbot (provisoires : développées à l'étape 5)."""

from django.shortcuts import render

from comptes.decorateurs import role_requis


@role_requis("etudiant")
def conversation(request):
    return render(request, "bientot.html", {"titre": "Parler à Galet"})
