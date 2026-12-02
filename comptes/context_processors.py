"""
Processeurs de contexte : variables disponibles dans TOUS les gabarits.

- `navigation` : les entrées de menu selon le rôle de l'utilisateur, avec
  l'entrée active (pour l'afficher clairement, cf. docs/UX.md §1).
- `demo` : affiche ou non le bandeau « version de démonstration ».
"""

from django.conf import settings
from django.urls import reverse

# (libellé, icône Bootstrap Icons, nom de la route, pages qui activent l'entrée)
# Une entrée est « active » si la page courante figure dans sa liste ; une
# liste se terminant par « : » couvre toute une application (ex. "planning:").
MENU_ETUDIANT = [
    ("Accueil", "bi-house", "comptes:tableau_de_bord", ["comptes:tableau_de_bord"]),
    ("Parler", "bi-chat-heart", "chatbot:conversation", ["chatbot:"]),
    ("Rendez-vous", "bi-calendar-heart", "rendezvous:index", ["rendezvous:"]),
    ("Planning", "bi-grid-3x3-gap", "planning:semaine", ["planning:"]),
]
MENU_PSYCHIATRE = [
    ("Accueil", "bi-house", "comptes:tableau_de_bord", ["comptes:tableau_de_bord"]),
    ("Créneaux", "bi-clock", "rendezvous:creneaux",
     ["rendezvous:creneaux", "rendezvous:basculer", "rendezvous:basculer_journee"]),
    ("Rendez-vous", "bi-calendar-check", "rendezvous:demandes",
     ["rendezvous:demandes", "rendezvous:note", "rendezvous:annuler"]),
]


def est_actif(vue, motifs):
    return any(vue.startswith(m) if m.endswith(":") else vue == m for m in motifs)


def navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {"menu": []}

    entrees = MENU_PSYCHIATRE if user.est_psychiatre else MENU_ETUDIANT
    vue = request.resolver_match.view_name if request.resolver_match else ""
    # Nombre de notifications non lues : pastille sur l'entrée « Rendez-vous »
    non_lues = user.notifications.filter(lue=False).count()
    menu = []
    for libelle, icone, route, motifs in entrees:
        actif = est_actif(vue, motifs)
        pastille = non_lues if libelle == "Rendez-vous" else 0
        menu.append({"libelle": libelle, "icone": icone, "url": reverse(route),
                     "actif": actif, "pastille": pastille})
    return {"menu": menu}


def demo(request):
    return {"bandeau_demo": settings.BANDEAU_DEMO}
