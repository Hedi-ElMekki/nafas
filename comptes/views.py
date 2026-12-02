"""
Vues de l'application comptes : accueil public, inscription, connexion,
déconnexion, tableau de bord (selon le rôle) et page de confidentialité.

Rappel Django (architecture MVT) : une vue reçoit la requête HTTP, utilise
les modèles et les formulaires, puis renvoie un gabarit (template) rendu.
"""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.utils import timezone

from planning.services import examens_a_venir
from rendezvous import services
from rendezvous.models import Creneau, RendezVous

from .forms import ConnexionForm, InscriptionForm


def accueil(request):
    """Page publique de présentation ; un utilisateur connecté va directement
    à son tableau de bord."""
    if request.user.is_authenticated:
        return redirect("comptes:tableau_de_bord")
    return render(request, "comptes/accueil.html")


def inscription(request):
    if request.user.is_authenticated:
        return redirect("comptes:tableau_de_bord")
    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            utilisateur = form.save()
            login(request, utilisateur)
            messages.success(request, f"Bienvenue {utilisateur.first_name}, ton compte est créé.")
            return redirect("comptes:tableau_de_bord")
    else:
        form = InscriptionForm()
    return render(request, "comptes/inscription.html", {"form": form})


class Connexion(LoginView):
    template_name = "comptes/connexion.html"
    authentication_form = ConnexionForm
    redirect_authenticated_user = True


class Deconnexion(LogoutView):
    """Déconnexion uniquement en POST (protégée par le jeton CSRF)."""

    def post(self, request, *args, **kwargs):
        reponse = super().post(request, *args, **kwargs)
        messages.info(request, "Tu es déconnecté. À bientôt.")
        return reponse


@login_required
def tableau_de_bord(request):
    """Un seul point d'entrée, deux tableaux de bord selon le rôle."""
    if request.user.est_psychiatre:
        mes_rdv = RendezVous.objects.filter(creneau__psychiatre=request.user, creneau__debut__gt=timezone.now())
        return render(request, "comptes/tableau_psychiatre.html", {
            "nb_en_attente": mes_rdv.filter(statut=RendezVous.Statut.EN_ATTENTE).count(),
            "prochains": mes_rdv.filter(statut=RendezVous.Statut.CONFIRME).select_related("creneau", "etudiant")[:3],
            "nb_libres": services.creneaux_disponibles().filter(psychiatre=request.user).count(),
            "nb_creneaux": Creneau.objects.filter(psychiatre=request.user, debut__gt=timezone.now()).count(),
        })
    return render(request, "comptes/tableau_etudiant.html", {
        "rdv": services.rdv_a_venir(request.user),
        "nb_cours": request.user.cours.count(),
        "examen": examens_a_venir(request.user).first(),
    })


def confidentialite(request):
    return render(request, "comptes/confidentialite.html")
