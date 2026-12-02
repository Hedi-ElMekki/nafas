"""
Emploi du temps de démonstration, transcrit à partir de l'emploi du temps
réel de la classe GBM2 (semestre 1, 2026-2027).

- Les noms des enseignants ne sont volontairement PAS repris (données personnelles).
- Quand deux groupes avaient des TP en parallèle, un seul groupe est conservé.
- Les dates d'examens sont fictives (relatives à la date du jour).

Format : (jour 0=lundi…5=samedi, début, fin, matière, salle)
"""

EMPLOI_DU_TEMPS = [
    (0, "08:30", "10:00", "Systèmes d'exploitation Linux", "Salle 13"),
    (0, "10:15", "11:45", "Traitement des signaux physiologiques", "Salle 13"),
    (0, "12:45", "14:45", "Compatibilité électromagnétique (TP)", "Labo 29"),
    (0, "15:00", "16:30", "Compatibilité électromagnétique", "Salle 19"),
    (1, "08:30", "10:00", "Sécurité réseau", "Salle 4C"),
    (1, "10:15", "11:45", "Réseaux et protocoles", "Salle 4C"),
    (1, "12:45", "14:45", "Réseaux et protocoles (TP)", "Labo 36"),
    (2, "08:30", "10:45", "Imagerie médicale non ionisante", "Salle 32"),
    (2, "12:00", "14:15", "Électronique de puissance", "Labo 27"),
    (3, "08:30", "10:45", "Imagerie médicale ionisante", "Salle 31"),
    (3, "11:30", "13:00", "Systèmes embarqués", "Salle 31"),
    (3, "13:00", "16:00", "Systèmes embarqués (TP)", "Labo 35"),
    (4, "08:30", "10:00", "Développement Web", "Salle 18"),
    (4, "10:30", "12:30", "Développement Web (TP)", "Labo 33"),
    (4, "13:15", "14:45", "Intelligence économique", "Salle 26"),
    (4, "14:45", "16:45", "Développement Web (TP)", "Labo 36"),
    (5, "08:30", "10:00", "Innovation et design thinking", "Salle 10"),
    (5, "10:00", "11:45", "Électronique de puissance (TP)", "Labo 29"),
]

# (matière, dans combien de jours, heure)
EXAMENS = [
    ("Développement Web", 6, "09:00"),
    ("Systèmes d'exploitation Linux", 9, "08:30"),
    ("Réseaux et protocoles", 13, "10:00"),
]


def charger(etudiant):
    """Remplace le planning de l'étudiant par les données de démonstration."""
    from datetime import time, timedelta

    from django.utils import timezone

    from .models import Cours, Examen

    def heure(texte):
        return time(*map(int, texte.split(":")))

    Cours.objects.filter(etudiant=etudiant).delete()
    Examen.objects.filter(etudiant=etudiant).delete()
    Cours.objects.bulk_create(
        Cours(etudiant=etudiant, jour=j, heure_debut=heure(d), heure_fin=heure(f), matiere=m, salle=s)
        for j, d, f, m, s in EMPLOI_DU_TEMPS
    )
    Examen.objects.bulk_create(
        Examen(etudiant=etudiant, matiere=m, date=timezone.localdate() + timedelta(days=n), heure=heure(h))
        for m, n, h in EXAMENS
    )
