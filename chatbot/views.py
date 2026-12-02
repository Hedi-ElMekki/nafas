"""
Vues du chatbot : page de conversation, envoi d'un message (HTMX), effacement.

HTMX : le formulaire envoie le message en arrière-plan ; le serveur renvoie
seulement le morceau de HTML à ajouter (les deux bulles), sans recharger la
page. Sans JavaScript, le même formulaire fonctionne en envoi classique.
"""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from comptes.decorateurs import role_requis

from . import config_crise, moteur
from .forms import MessageForm
from .models import MessageChat
from .regles import SUGGESTIONS

CONTEXTE_CRISE = {"numeros": config_crise.NUMEROS_URGENCE, "contact_institut": config_crise.CONTACT_INSTITUT}


@role_requis("etudiant")
def conversation(request):
    historique = MessageChat.objects.filter(etudiant=request.user).order_by("-cree_le", "-pk")[:100]
    return render(request, "chatbot/conversation.html", {
        "historique": list(reversed(historique)),  # une liste (un itérateur serait toujours « vrai »)
        "suggestions": SUGGESTIONS,
        "form": MessageForm(),
        **CONTEXTE_CRISE,
    })


@role_requis("etudiant")
@require_POST
def envoyer(request):
    htmx = request.headers.get("HX-Request") == "true"
    form = MessageForm(request.POST)
    if not form.is_valid():
        erreur = form.errors["texte"][0]
        if htmx:
            return render(request, "chatbot/_erreur.html", {"erreur": erreur})
        messages.error(request, erreur)
        return redirect("chatbot:conversation")

    message, reponse_galet, reponse = moteur.traiter(request.user, form.cleaned_data["texte"])
    if htmx:
        return render(request, "chatbot/_echange.html", {
            "nouveaux": [message, reponse_galet],
            "suggestions": reponse.suggestions,
            "proposer_rdv": reponse.proposer_rdv,
            **CONTEXTE_CRISE,
        })
    return redirect("chatbot:conversation")


@role_requis("etudiant")
def effacer(request):
    """Confirmation (GET) puis suppression définitive de l'historique (POST)."""
    if request.method == "POST":
        nombre, _ = MessageChat.objects.filter(etudiant=request.user).delete()
        messages.success(request, "Ta conversation a été effacée." if nombre else "Il n'y avait rien à effacer.")
        return redirect("chatbot:conversation")
    return render(request, "chatbot/effacer.html", {
        "nombre": MessageChat.objects.filter(etudiant=request.user).count()
    })
