"""
Moteur à règles de Galet : fonctionne SANS Internet et sans IA.

Il reconnaît une intention à partir de mots-clés, puis construit une réponse
à partir de modèles de phrases et du planning RÉEL de l'étudiant (examens,
créneaux libres). C'est le repli automatique si l'IA est indisponible.

Ton : tutoiement, on valide l'émotion avant de proposer, jamais de
diagnostic ni de prescription (voir branding/ : ton et voix).
"""

import re
from dataclasses import dataclass, field
from datetime import timedelta

from django.utils import timezone
from django.utils.formats import date_format

from planning import services as planning
from planning.models import Cours

from .crise import normaliser

JOURS = dict(Cours.Jour.choices)


@dataclass
class Reponse:
    texte: str
    suggestions: list = field(default_factory=list)   # boutons de relance
    proposer_rdv: bool = False                         # mettre en avant « Prendre rendez-vous »


def heure(t):
    return f"{t.hour} h {t.minute:02d}" if t.minute else f"{t.hour} h"


# --- Contexte du planning (réutilisé par l'IA à l'étape 6) ---------------------------------

def contexte_planning(etudiant):
    """Résumé du planning : prochains examens et créneaux libres des 7 prochains jours."""
    aujourd_hui = timezone.localdate()
    examens = [
        {"matiere": e.matiere, "date": e.date, "dans": (e.date - aujourd_hui).days}
        for e in planning.examens_a_venir(etudiant)[:5]
    ]
    libres_semaine = planning.creneaux_libres(etudiant) if etudiant.cours.exists() else {}
    maintenant = timezone.localtime()
    libres = []
    for decalage in range(7):
        jour = aujourd_hui + timedelta(days=decalage)
        for debut, fin in libres_semaine.get(jour.weekday(), []):
            if decalage == 0:
                # Aujourd'hui : ignorer ce qui est passé, commencer au prochain quart d'heure
                minutes = maintenant.hour * 60 + maintenant.minute
                minutes = min(-(-minutes // 15) * 15, 23 * 60 + 45)
                if planning.en_minutes(fin) - minutes < planning.DUREE_LIBRE_MIN:
                    continue
                debut = max(debut, planning.en_heure(minutes))
            libres.append({"date": jour, "debut": debut, "fin": fin})
    return {"examens": examens, "libres": libres, "a_des_cours": bool(libres_semaine)}


def decrire_libres(libres, avant=None, maximum=3):
    """« lundi 7 décembre de 11 h 45 à 12 h 45 ; … » (au plus `maximum` créneaux)."""
    choisis = [l for l in libres if avant is None or l["date"] < avant][:maximum]
    return " ; ".join(
        f"{date_format(l['date'], 'l j F')} de {heure(l['debut'])} à {heure(l['fin'])}" for l in choisis
    )


# --- Intentions ------------------------------------------------------------------------------

INTENTIONS = [
    ("examens", ["examen", "exam", "partiel", "ds ", "controle", "reviser", "revision", "rattrapage", "imti7an", "امتحان"]),
    ("organisation", ["organis", "planning", "emploi du temps", "trop de choses", "debord", "pas le temps", "retard", "procrastin"]),
    ("sommeil", ["dors", "dormir", "sommeil", "insomnie", "nuit blanche", "fatigue", "epuise", "crevé", "creve"]),
    ("anxiete", ["stress", "angoiss", "anxi", "panique", "peur", "nerveux", "pression", "respir", "calme"]),
    ("tristesse", ["triste", "seul", "deprim", "pleure", "vide", "nul", "rien ne va", "mal", "parler"]),
    ("rdv", ["rendez", "rdv", "psychiatre", "psy ", "consultation", "medecin", "professionnel"]),
    ("salutation", ["bonjour", "salut", "coucou", "hello", "bonsoir", "aslema", "ahla", "slt"]),
    ("merci", ["merci", "thanks", "chokran", "yaatik saha", "ca va mieux", "au revoir", "bye"]),
]

SUGGESTIONS = ["Mes examens approchent", "Je dors mal", "Je suis stressé", "Trop de choses à faire"]


def intention(texte):
    """Première intention dont un mot-clé apparaît en DÉBUT de mot
    (« mal » reconnaît « mal » mais pas « normal »)."""
    t = f" {normaliser(texte)} "
    for nom, mots in INTENTIONS:
        if any(re.search(r"(?<![a-z0-9])" + re.escape(m), t) for m in mots):
            return nom
    return None


def repondre(etudiant, texte):
    """Choisit l'intention et construit la réponse."""
    nom = intention(texte)
    ctx = contexte_planning(etudiant)
    return {
        "examens": reponse_examens,
        "organisation": reponse_organisation,
        "sommeil": reponse_sommeil,
        "anxiete": reponse_anxiete,
        "tristesse": reponse_tristesse,
        "rdv": reponse_rdv,
        "salutation": reponse_salutation,
        "merci": reponse_merci,
    }.get(nom, reponse_inconnue)(etudiant, ctx)


def reponse_examens(etudiant, ctx):
    if not ctx["examens"]:
        return Reponse(
            "Les examens, ça met la pression, c'est normal de le ressentir.\n"
            "Ajoute tes dates d'examens dans Planning : je pourrai te proposer des révisions "
            "dans tes vrais créneaux libres.",
            ["Je suis stressé", "Trop de choses à faire"],
        )
    e = ctx["examens"][0]
    quand = "aujourd'hui" if e["dans"] == 0 else "demain" if e["dans"] == 1 else f"dans {e['dans']} jours"
    texte = f"Ton examen de {e['matiere']} est {quand}. C'est normal de sentir la pression monter.\n"
    libres = decrire_libres(ctx["libres"], avant=e["date"])
    if libres:
        texte += (f"Tu as des créneaux libres avant : {libres}.\n"
                  "Une idée : des séances de 45 minutes avec 10 minutes de pause entre chaque. "
                  "Commence par les notions que tu maîtrises le moins, et garde la veille pour une relecture légère.")
    elif not ctx["a_des_cours"]:
        texte += "Ajoute ton emploi du temps dans Planning : je pourrai repérer tes créneaux libres pour réviser."
    else:
        texte += "Ta semaine est chargée. Même 20 minutes de relecture par jour comptent : vise la régularité plutôt que la durée."
    return Reponse(texte, ["Je suis stressé", "Je dors mal"])


def reponse_organisation(etudiant, ctx):
    texte = "Quand tout s'accumule, on ne sait plus par où commencer. C'est fréquent.\n"
    libres = decrire_libres(ctx["libres"])
    if libres:
        texte += (f"Tes prochains créneaux libres : {libres}.\n"
                  "Choisis UNE tâche pour le premier créneau, la plus petite possible. Finir quelque chose "
                  "aide à relancer le reste.")
    else:
        texte += ("Essaie de lister tout ce que tu as à faire, puis entoure les trois tâches les plus urgentes. "
                  "Ajoute ton emploi du temps dans Planning pour que je repère tes créneaux libres.")
    return Reponse(texte, ["Mes examens approchent", "Je suis stressé"])


def reponse_sommeil(etudiant, ctx):
    return Reponse(
        "Mal dormir rend tout plus lourd, surtout en période d'examens.\n"
        "Quelques pistes simples : se coucher et se lever à heures régulières, éviter les écrans "
        "dans la demi-heure avant de dormir, et ne pas réviser dans ton lit.\n"
        "Si le manque de sommeil dure, parles-en au psychiatre de l'institut.",
        ["Je suis stressé", "Mes examens approchent"], proposer_rdv=True,
    )


def reponse_anxiete(etudiant, ctx):
    return Reponse(
        "Je comprends, le stress peut prendre beaucoup de place. On respire ensemble ?\n"
        "Inspire doucement par le nez pendant 4 secondes… puis expire pendant 4 secondes. "
        "Recommence cinq fois, à ton rythme.\n"
        "Ensuite, dis-moi ce qui te stresse le plus en ce moment.",
        ["Mes examens approchent", "Trop de choses à faire", "Juste parler"],
    )


def reponse_tristesse(etudiant, ctx):
    return Reponse(
        "Merci de me le dire. Ce que tu ressens compte.\n"
        "Je suis un assistant automatique : je peux t'écouter et te proposer des pistes, mais "
        "parler à quelqu'un peut vraiment aider. Le psychiatre de l'institut reçoit le mardi, "
        "sans que tu aies à te justifier.",
        ["Je suis stressé", "Je dors mal"], proposer_rdv=True,
    )


def reponse_rdv(etudiant, ctx):
    return Reponse(
        "Le psychiatre de l'institut reçoit le mardi, de 8 h à 14 h, pour des séances de 30 minutes. "
        "Aucun motif n'est demandé.\nTu peux réserver avec le bouton « Prendre rendez-vous ».",
        proposer_rdv=True,
    )


def reponse_salutation(etudiant, ctx):
    # Pas de prénom : les réponses de Galet font partie de l'historique envoyé à l'IA
    return Reponse("Salut, je suis content de te lire. Qu'est-ce qui te pèse aujourd'hui ?", SUGGESTIONS)


def reponse_merci(etudiant, ctx):
    return Reponse("Avec plaisir. Je suis là quand tu en as besoin. Prends soin de toi.")


def reponse_inconnue(etudiant, ctx):
    # Être honnête plutôt que répondre à côté (NN/g : The User Experience of Chatbots)
    return Reponse(
        "Je ne suis pas sûr de bien comprendre. Je peux t'aider à gérer le stress, le sommeil, "
        "tes révisions ou ton organisation. Tu peux aussi choisir une suggestion ci-dessous.",
        SUGGESTIONS,
    )
