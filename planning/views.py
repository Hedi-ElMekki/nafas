"""
Vues du planning : grille de la semaine, CRUD des cours et des examens.

Toutes les requêtes filtrent sur `etudiant=request.user` : un étudiant ne
peut ni voir, ni modifier, ni supprimer les données d'un autre (404).
"""

from math import ceil

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from comptes.decorateurs import role_requis

from . import services
from .forms import CoursForm, ExamenForm
from .models import Cours, Examen

PAS = 15  # minutes par ligne de la grille


def construire_grille(cours, libres):
    """Prépare les positions CSS Grid (ligne, colonne, hauteur) de chaque bloc.
    Colonne 1 = heures ; colonnes 2 à 7 = lundi à samedi ; ligne 1 = en-têtes."""
    h_debut = min([8] + [c.heure_debut.hour for c in cours])
    h_fin = max([18] + [ceil(services.en_minutes(c.heure_fin) / 60) for c in cours])

    def ligne(t):
        return (services.en_minutes(t) - h_debut * 60) // PAS + 2

    def hauteur(debut, fin):
        return max(1, ceil((services.en_minutes(fin) - services.en_minutes(debut)) / PAS))

    blocs = [
        {"type": "cours", "objet": c, "col": c.jour + 2, "ligne": ligne(c.heure_debut),
         "hauteur": hauteur(c.heure_debut, c.heure_fin)}
        for c in cours
    ]
    for jour, intervalles in libres.items():
        for debut, fin in intervalles:
            blocs.append({"type": "libre", "debut": debut, "fin": fin, "col": jour + 2,
                          "ligne": ligne(debut), "hauteur": hauteur(debut, fin)})
    heures = [{"h": h, "ligne": (h - h_debut) * 60 // PAS + 2} for h in range(h_debut, h_fin)]
    return {"blocs": blocs, "heures": heures, "nb_lignes": (h_fin - h_debut) * 60 // PAS}


def journees(cours, libres):
    """Version liste (mobile) : pour chaque jour, cours et créneaux libres dans l'ordre."""
    resultat = []
    for valeur, nom in Cours.Jour.choices:
        elements = [{"type": "cours", "debut": c.heure_debut, "fin": c.heure_fin, "objet": c}
                    for c in cours if c.jour == valeur]
        elements += [{"type": "libre", "debut": d, "fin": f} for d, f in libres[valeur]]
        resultat.append({"nom": nom, "elements": sorted(elements, key=lambda e: e["debut"])})
    return resultat


@role_requis("etudiant")
def semaine(request):
    cours = list(Cours.objects.filter(etudiant=request.user))
    libres = services.creneaux_libres(request.user) if cours else {}
    aujourd_hui = timezone.localdate()
    examens = [
        {"objet": e, "dans": (e.date - aujourd_hui).days}
        for e in services.examens_a_venir(request.user)
    ]
    return render(request, "planning/semaine.html", {
        "cours": cours,
        "grille": construire_grille(cours, libres) if cours else None,
        "journees": journees(cours, libres) if cours else [],
        "jours": Cours.Jour.choices,
        "examens": examens,
    })


def _formulaire(request, form_classe, objet, titre, message_ok):
    """Logique commune aux formulaires d'ajout et de modification."""
    form = form_classe(request.POST or None, instance=objet, etudiant=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, message_ok)
        return redirect("planning:semaine")
    matieres = sorted(set(Cours.objects.filter(etudiant=request.user).values_list("matiere", flat=True)))
    return render(request, "planning/formulaire.html", {"form": form, "titre": titre, "matieres": matieres})


@role_requis("etudiant")
def cours_formulaire(request, pk=None):
    cours = get_object_or_404(Cours, pk=pk, etudiant=request.user) if pk else None
    return _formulaire(request, CoursForm, cours,
                       "Modifier le cours" if pk else "Ajouter un cours",
                       "Cours modifié." if pk else "Cours ajouté à ta semaine.")


@role_requis("etudiant")
def examen_formulaire(request, pk=None):
    examen = get_object_or_404(Examen, pk=pk, etudiant=request.user) if pk else None
    return _formulaire(request, ExamenForm, examen,
                       "Modifier l'examen" if pk else "Ajouter un examen",
                       "Examen modifié." if pk else "Examen ajouté. Galet en tiendra compte dans ses conseils.")


@role_requis("etudiant")
def supprimer(request, modele, pk):
    """Confirmation (GET) puis suppression (POST) d'un cours ou d'un examen."""
    classe = {"cours": Cours, "examen": Examen}[modele]
    objet = get_object_or_404(classe, pk=pk, etudiant=request.user)
    if request.method == "POST":
        objet.delete()
        messages.success(request, f"« {objet.matiere} » a été supprimé.")
        return redirect("planning:semaine")
    return render(request, "planning/supprimer.html", {"objet": objet, "modele": modele})
