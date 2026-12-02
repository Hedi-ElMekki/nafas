"""
Vues de l'application comptes : accueil public, inscription, connexion,
déconnexion, tableau de bord (selon le rôle) et page de confidentialité.

Rappel Django (architecture MVT) : une vue reçoit la requête HTTP, utilise
les modèles et les formulaires, puis renvoie un gabarit (template) rendu.
"""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.utils import timezone

from planning.services import examens_a_venir
from rendezvous import services
from rendezvous.models import Creneau, RendezVous

from .decorateurs import role_requis
from .forms import ConnexionForm, InscriptionForm, SuppressionCompteForm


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


@login_required
def compte(request):
    """Mon compte : informations et gestion des données personnelles."""
    return render(request, "comptes/compte.html", {
        "nb_messages": request.user.messages_chat.count() if request.user.est_etudiant else 0,
    })


@role_requis("etudiant")
def supprimer_compte(request):
    """Suppression définitive du compte et de TOUTES ses données (droit à l'effacement).
    Les données liées (cours, examens, messages, rendez-vous, notifications) sont
    supprimées en cascade par la base de données (on_delete=CASCADE)."""
    utilisateur = request.user
    form = SuppressionCompteForm(request.POST or None, utilisateur=utilisateur)
    if request.method == "POST" and form.is_valid():
        # Le psychiatre est prévenu des rendez-vous à venir qui disparaissent
        a_venir = RendezVous.objects.filter(
            etudiant=utilisateur, statut__in=RendezVous.STATUTS_ACTIFS, creneau__debut__gt=timezone.now()
        ).select_related("creneau__psychiatre")
        for rdv in a_venir:
            services.notifier(
                rdv.creneau.psychiatre,
                f"Le rendez-vous du {services.formater(rdv.creneau.debut)} est annulé : l'étudiant a supprimé son compte.",
            )
        logout(request)
        utilisateur.delete()
        messages.success(request, "Ton compte et toutes tes données ont été supprimés. Prends soin de toi.")
        return redirect("comptes:accueil")
    return render(request, "comptes/supprimer_compte.html", {"form": form})


def erreur_csrf(request, reason=""):
    """Jeton CSRF absent ou expiré : message compréhensible au lieu de l'erreur technique."""
    return render(request, "403_csrf.html", status=403)
