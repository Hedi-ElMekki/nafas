"""Formulaire de demande de rendez-vous (validation côté serveur)."""

from django import forms

from .services import creneaux_disponibles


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
