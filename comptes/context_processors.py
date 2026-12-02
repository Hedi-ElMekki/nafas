"""
Processeurs de contexte : variables disponibles dans TOUS les gabarits.

- `navigation` : les entrées de menu selon le rôle de l'utilisateur, avec
  l'entrée active (pour l'afficher clairement, cf. docs/UX.md §1).
- `demo` : affiche ou non le bandeau « version de démonstration ».
"""

from django.conf import settings
from django.urls import reverse

# (libellé, icône Bootstrap Icons, nom de la route)
MENU_ETUDIANT = [
    ("Accueil", "bi-house", "comptes:tableau_de_bord"),
    ("Parler", "bi-chat-heart", "chatbot:conversation"),
    ("Rendez-vous", "bi-calendar-heart", "rendezvous:index"),
    ("Planning", "bi-grid-3x3-gap", "planning:semaine"),
]
MENU_PSYCHIATRE = [
    ("Accueil", "bi-house", "comptes:tableau_de_bord"),
    ("Créneaux", "bi-clock", "rendezvous:creneaux"),
    ("Rendez-vous", "bi-calendar-check", "rendezvous:demandes"),
]


def navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {"menu": []}

    entrees = MENU_PSYCHIATRE if user.est_psychiatre else MENU_ETUDIANT
    vue = request.resolver_match.view_name if request.resolver_match else ""
    # Nombre de notifications non lues : pastille sur l'entrée « Rendez-vous »
    non_lues = user.notifications.filter(lue=False).count()
    menu = []
    for libelle, icone, route in entrees:
        # Une entrée est active si la page courante appartient à la même
        # application (ex. toutes les pages « planning:… » activent Planning).
        espace = route.split(":")[0]
        actif = vue == route if espace == "comptes" else vue.startswith(espace + ":")
        pastille = non_lues if libelle == "Rendez-vous" else 0
        menu.append({"libelle": libelle, "icone": icone, "url": reverse(route),
                     "actif": actif, "pastille": pastille})
    return {"menu": menu}


def demo(request):
    return {"bandeau_demo": settings.BANDEAU_DEMO}
