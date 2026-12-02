"""
Détection de détresse aiguë (idées suicidaires, automutilation).

Principe de sécurité : cette détection est faite PAR RÈGLES, AVANT tout appel
à l'IA. Elle est donc prévisible, testable et fonctionne hors ligne. Si elle
se déclenche, l'IA n'est pas appelée et un message fixe est affiché.

On préfère un faux positif (afficher les numéros d'aide sans raison) à un
faux négatif (passer à côté d'une détresse réelle).

⚠ Liste à faire relire par l'équipe, en particulier les expressions en derja.
"""

import re
import unicodedata

EXPRESSIONS = [
    # Français
    "suicide", "suicider", "suicidaire", "me tuer", "me foutre en l air",
    "mettre fin a mes jours", "mettre fin a ma vie", "en finir avec la vie", "en finir avec moi",
    "envie d en finir", "envie de mourir", "veux mourir", "voudrais mourir", "aimerais mourir",
    "plus envie de vivre", "pas envie de vivre", "plus de raison de vivre", "aucune raison de vivre",
    "mieux sans moi", "personne ne me regretterait", "disparaitre pour toujours",
    "me faire du mal", "me scarifier", "scarification", "automutil", "me mutiler",
    "overdose", "avaler tous mes medicaments",
    # Anglais
    "kill myself", "end my life", "want to die", "wanna die", "self harm", "hurt myself", "no reason to live",
    # Derja tunisienne écrite en lettres latines (arabizi)
    "nheb nmout", "n7eb nmout", "nhab nmout", "nheb nmot", "n7eb nmot",
    "nektel rou7i", "naktel rou7i", "nektel rouhi", "naktel rouhi", "n9atel rou7i", "nqatel rou7i",
    "nantaher", "bech nantaher",
    # Arabe et derja en écriture arabe
    "انتحار", "انتحر", "نحب نموت", "نقتل روحي", "اقتل نفسي", "أقتل نفسي", "اريد ان اموت", "أريد أن أموت",
]


def normaliser(texte):
    """Minuscules, sans signes diacritiques (accents latins, chadda et hamza
    arabes : « أ » devient « ا »), ponctuation remplacée par des espaces."""
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    texte = re.sub(r"[’'`´\-_.,;:!?()\"«»…]+", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()


_EXPRESSIONS_NORMALISEES = [normaliser(e) for e in EXPRESSIONS]


def detecter(texte):
    """Renvoie l'expression détectée, ou None."""
    t = f" {normaliser(texte)} "
    for expression in _EXPRESSIONS_NORMALISEES:
        if expression in t:
            return expression
    return None
