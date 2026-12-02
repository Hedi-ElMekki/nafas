"""
Formulaires du planning, validés côté serveur :
- heure de fin après l'heure de début, dans une plage raisonnable ;
- pas de chevauchement avec un autre cours du même jour ;
- examen à une date qui n'est pas passée.
"""

from datetime import time

from django import forms
from django.utils import timezone
from django.utils.formats import date_format

from comptes.forms import StyleNafasMixin

from .models import Cours, Examen
from .services import chevauchement

HEURE_MIN, HEURE_MAX = time(7, 0), time(21, 0)


class CoursForm(StyleNafasMixin, forms.ModelForm):
    class Meta:
        model = Cours
        fields = ["matiere", "jour", "heure_debut", "heure_fin", "salle"]
        widgets = {
            "matiere": forms.TextInput(attrs={"autocomplete": "off"}),
            "heure_debut": forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"),
            "heure_fin": forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"),
        }
        help_texts = {"salle": "Par exemple : labo 35, amphi B."}
        error_messages = {
            "matiere": {"required": "Indique le nom de la matière."},
            "jour": {"required": "Choisis le jour du cours."},
            "heure_debut": {"required": "Indique l'heure de début.", "invalid": "Indique l'heure au format 08:30."},
            "heure_fin": {"required": "Indique l'heure de fin.", "invalid": "Indique l'heure au format 10:00."},
        }

    def __init__(self, *args, etudiant, **kwargs):
        self.etudiant = etudiant
        super().__init__(*args, **kwargs)
        self.fields["jour"].choices = [("", "Choisis un jour")] + list(Cours.Jour.choices)

    def clean_matiere(self):
        return self.cleaned_data["matiere"].strip()

    def clean(self):
        donnees = super().clean()
        jour, debut, fin = donnees.get("jour"), donnees.get("heure_debut"), donnees.get("heure_fin")
        if debut and fin:
            if fin <= debut:
                self.add_error("heure_fin", "Indique une heure de fin après l'heure de début.")
            elif debut < HEURE_MIN or fin > HEURE_MAX:
                self.add_error("heure_debut", "Les cours doivent se situer entre 7 h et 21 h.")
            elif jour is not None:
                conflit = chevauchement(self.etudiant, jour, debut, fin, exclure_pk=self.instance.pk)
                if conflit:
                    self.add_error(
                        "heure_debut",
                        f"Ce créneau chevauche « {conflit.matiere} » "
                        f"({conflit.heure_debut:%H:%M}–{conflit.heure_fin:%H:%M}). Modifie les heures.",
                    )
        return donnees

    def save(self, commit=True):
        self.instance.etudiant = self.etudiant  # le propriétaire vient de la session, jamais du formulaire
        return super().save(commit)


class ExamenForm(StyleNafasMixin, forms.ModelForm):
    class Meta:
        model = Examen
        fields = ["matiere", "date", "heure"]
        widgets = {
            "matiere": forms.TextInput(attrs={"autocomplete": "off", "list": "matieres"}),
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "heure": forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"),
        }
        error_messages = {
            "matiere": {"required": "Indique le nom de la matière."},
            "date": {"required": "Indique la date de l'examen.", "invalid": "Indique la date au format jj/mm/aaaa."},
            "heure": {"invalid": "Indique l'heure au format 09:00."},
        }

    def __init__(self, *args, etudiant, **kwargs):
        self.etudiant = etudiant
        super().__init__(*args, **kwargs)
        # Le sélecteur de date ne propose pas les dates passées (NN/g : Date Input)
        self.fields["date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_matiere(self):
        return self.cleaned_data["matiere"].strip()

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date < timezone.localdate():
            raise forms.ValidationError(
                f"Cette date est passée. Choisis le {date_format(timezone.localdate(), 'j F')} ou une date suivante."
            )
        return date

    def save(self, commit=True):
        self.instance.etudiant = self.etudiant
        return super().save(commit)
