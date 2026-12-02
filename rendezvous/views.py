"""
Vues des rendez-vous.

Étudiant   : voir les créneaux libres, demander, annuler, consulter l'historique.
Psychiatre : générer et bloquer ses créneaux, confirmer, refuser, annuler.

Les règles métier sont dans services.py ; les vues ne font qu'orchestrer :
lire la requête, appeler le service, afficher le résultat.
"""

from itertools import groupby

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from comptes.decorateurs import role_requis

from . import services
from .forms import DemandeForm
from .models import Creneau, Notification, RendezVous


def par_jour(creneaux):
    """Regroupe une liste de créneaux par date locale : [(date, [créneaux…]), …]."""
    return [(jour, list(groupe)) for jour, groupe in
            groupby(creneaux, key=lambda c: timezone.localtime(c.debut).date())]


def marquer_notifications_lues(utilisateur):
    Notification.objects.filter(destinataire=utilisateur, lue=False).update(lue=True)


# --- Étudiant ---------------------------------------------------------------------------

@role_requis("etudiant")
def index(request):
    """Page « Mes rendez-vous » : RDV à venir, créneaux libres, historique."""
    if request.method == "POST":
        form = DemandeForm(request.POST)
        if form.is_valid():
            creneau = form.cleaned_data["creneau"]
            try:
                services.demander(request.user, creneau)
                messages.success(
                    request,
                    f"Demande envoyée pour le {services.formater(creneau.debut)}. "
                    f"Le psychiatre doit la confirmer : tu verras sa réponse ici.",
                )
                return redirect("rendezvous:index")
            except services.RegleRendezVous as erreur:
                messages.error(request, str(erreur))
        else:
            messages.error(request, form.errors["creneau"][0])
        return redirect("rendezvous:index")

    rdv = services.rdv_a_venir(request.user)
    historique = (
        RendezVous.objects.filter(etudiant=request.user)
        .exclude(pk=rdv.pk if rdv else None)
        .select_related("creneau__psychiatre")
        .order_by("-creneau__debut")[:10]
    )
    notifications = list(request.user.notifications.filter(lue=False))
    marquer_notifications_lues(request.user)
    return render(request, "rendezvous/etudiant.html", {
        "rdv": rdv,
        "jours": par_jour(services.creneaux_disponibles()) if not rdv else [],
        "historique": historique,
        "notifications": notifications,
    })


@login_required
def annuler(request, pk):
    """Confirmation (GET) puis annulation (POST) d'un rendez-vous.
    Un utilisateur ne peut atteindre que ses propres rendez-vous (sinon 404)."""
    rdv = get_object_or_404(
        RendezVous.objects.select_related("creneau__psychiatre", "etudiant"),
        Q(etudiant=request.user) | Q(creneau__psychiatre=request.user), pk=pk,
    )
    retour = "rendezvous:demandes" if request.user.est_psychiatre else "rendezvous:index"
    if request.method == "POST":
        try:
            services.annuler(request.user, rdv)
            messages.success(request, f"Le rendez-vous du {services.formater(rdv.creneau.debut)} est annulé.")
        except services.RegleRendezVous as erreur:
            messages.error(request, str(erreur))
        return redirect(retour)
    if not rdv.peut_etre_annule:
        messages.error(request, "Ce rendez-vous ne peut plus être annulé (déjà passé ou déjà terminé).")
        return redirect(retour)
    return render(request, "rendezvous/annuler.html", {"rdv": rdv, "retour": retour})


# --- Psychiatre --------------------------------------------------------------------------

@role_requis("psychiatre")
def creneaux(request):
    """Agenda des créneaux à venir du psychiatre, avec leur état."""
    if request.method == "POST":
        nombre = services.generer_creneaux(request.user)
        if nombre:
            messages.success(request, f"{nombre} créneaux ajoutés sur les {services.SEMAINES_A_GENERER} prochains mardis.")
        else:
            messages.info(request, "Vos créneaux des 8 prochains mardis existent déjà : rien à ajouter.")
        return redirect("rendezvous:creneaux")

    a_venir = (
        Creneau.objects.filter(psychiatre=request.user, debut__gt=timezone.now())
        .prefetch_related("rendezvous__etudiant")
    )
    for c in a_venir:
        c.actif = next((r for r in c.rendezvous.all() if r.est_actif), None)
    return render(request, "rendezvous/creneaux.html", {"jours": par_jour(a_venir)})


@role_requis("psychiatre")
@require_POST
def basculer(request, pk):
    creneau = get_object_or_404(Creneau, pk=pk, psychiatre=request.user)
    try:
        services.basculer_blocage(request.user, creneau)
        etat = "bloqué" if creneau.bloque else "de nouveau proposé aux étudiants"
        messages.success(request, f"Le créneau du {services.formater(creneau.debut)} est {etat}.")
    except services.RegleRendezVous as erreur:
        messages.error(request, str(erreur))
    return redirect("rendezvous:creneaux")


@role_requis("psychiatre")
def demandes(request):
    """Demandes en attente, rendez-vous confirmés à venir, historique."""
    mes_rdv = RendezVous.objects.filter(creneau__psychiatre=request.user).select_related("creneau", "etudiant")
    maintenant = timezone.now()
    contexte = {
        "en_attente": mes_rdv.filter(statut=RendezVous.Statut.EN_ATTENTE, creneau__debut__gt=maintenant),
        "confirmes": mes_rdv.filter(statut=RendezVous.Statut.CONFIRME, creneau__debut__gt=maintenant),
        "historique": mes_rdv.filter(
            Q(creneau__debut__lte=maintenant) | Q(statut__in=[RendezVous.Statut.REFUSE, RendezVous.Statut.ANNULE])
        ).order_by("-creneau__debut")[:20],
        "notifications": list(request.user.notifications.filter(lue=False)),
    }
    marquer_notifications_lues(request.user)
    return render(request, "rendezvous/demandes.html", contexte)


@role_requis("psychiatre")
@require_POST
def repondre(request, pk, decision):
    rdv = get_object_or_404(RendezVous.objects.select_related("creneau", "etudiant"),
                            pk=pk, creneau__psychiatre=request.user)
    try:
        if decision == "confirmer":
            services.confirmer(request.user, rdv)
            messages.success(request, f"Rendez-vous confirmé avec {rdv.etudiant.get_full_name()}.")
        else:
            services.refuser(request.user, rdv)
            messages.info(request, f"Demande de {rdv.etudiant.get_full_name()} refusée ; le créneau est de nouveau libre.")
    except services.RegleRendezVous as erreur:
        messages.error(request, str(erreur))
    return redirect("rendezvous:demandes")
