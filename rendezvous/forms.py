"""Formulaire de demande de rendez-vous (validation côté serveur)."""

from django import forms

from .services import NOTE_LONGUEUR_MAX, creneaux_disponibles


class DemandeForm(forms.Form):
    # Seuls les créneaux réellement disponibles sont acceptés : un identifiant
    # modifié à la main dans la page est refusé par le serveur.
    creneau = forms.ModelChoiceField(
        queryset=creneaux_disponibles(),
        error_messages={
            "required": "Choisis un créneau dans la liste.",
            "invalid_choice": "Ce créneau n'est plus disponible. Choisis-en un autre dans la liste.",
        },
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Requête recalculée à chaque formulaire (l'heure « maintenant » change)
        self.fields["creneau"].queryset = creneaux_disponibles()


class NoteForm(forms.Form):
    note = forms.CharField(
        label="Note privée",
        required=False,  # une note vide efface la note
        max_length=NOTE_LONGUEUR_MAX,
        widget=forms.Textarea(attrs={"rows": 10, "class": "form-control"}),
        help_text="Visible par vous seul. Chiffrée dans la base de données, "
                  "jamais affichée à l'étudiant ni à l'administrateur.",
        error_messages={"max_length": f"La note est trop longue : {NOTE_LONGUEUR_MAX} caractères au maximum."},
    )
