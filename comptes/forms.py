"""
Formulaires de l'application comptes.

La validation se fait CÔTÉ SERVEUR (méthodes clean_*), quoi qu'il arrive
dans le navigateur. Les messages d'erreur suivent docs/UX.md : clairs,
constructifs, sans le mot « invalide ».
"""

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone

from . import limitation
from .models import Utilisateur


class StyleNafasMixin:
    """Ajoute les classes Bootstrap et les attributs d'accessibilité aux
    champs, puis marque visuellement les champs en erreur."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nom, champ in self.fields.items():
            widget = champ.widget
            if isinstance(widget, forms.CheckboxInput):
                continue
            classe = "form-select" if isinstance(widget, forms.Select) else "form-control"
            widget.attrs["class"] = f"{widget.attrs.get('class', '')} {classe}".strip()
            id_champ = f"id_{nom}"
            widget.attrs["aria-describedby"] = f"{id_champ}-aide {id_champ}-erreur"
            if champ.required:
                widget.attrs["aria-required"] = "true"

    def add_error(self, field, error):
        # Appelée par Django pour chaque erreur : on marque le champ concerné
        super().add_error(field, error)
        for nom in self.errors:
            if nom in self.fields:
                attrs = self.fields[nom].widget.attrs
                if "is-invalid" not in attrs.get("class", ""):
                    attrs["class"] = f"{attrs.get('class', '')} is-invalid".strip()
                attrs["aria-invalid"] = "true"


class InscriptionForm(StyleNafasMixin, forms.ModelForm):
    """Inscription d'un étudiant : le minimum de champs (NN/g : Web Form Design)."""

    password = forms.CharField(
        label="Mot de passe",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        # Règles annoncées dès le départ, pas seulement en cas d'erreur
        help_text=(
            "<ul class='regles-mdp'><li>au moins 8 caractères</li>"
            "<li>pas uniquement des chiffres</li>"
            "<li>pas un mot de passe trop courant ni proche de ton nom</li></ul>"
        ),
    )
    consentement = forms.BooleanField(
        label="J'accepte que Nafas conserve mes données pour fonctionner, "
              "comme décrit dans la page Confidentialité.",
        error_messages={"required": "Coche cette case pour créer ton compte : "
                                    "sans elle, Nafas ne peut pas conserver tes données."},
    )

    class Meta:
        model = Utilisateur
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Prénom", "last_name": "Nom", "email": "Adresse e-mail"}
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Prénom et nom sont facultatifs dans le modèle Django : on les exige ici
        for nom in ("first_name", "last_name"):
            self.fields[nom].required = True
            self.fields[nom].widget.attrs["aria-required"] = "true"
            self.fields[nom].error_messages["required"] = (
                f"Indique ton {self.fields[nom].label.lower()}."
            )
        self.fields["email"].error_messages.update({
            "required": "Indique ton adresse e-mail.",
            "invalid": "Vérifie ton adresse e-mail : elle doit ressembler à nom@exemple.com.",
        })
        self.fields["password"].error_messages["required"] = "Choisis un mot de passe."

    def clean_first_name(self):
        return self.cleaned_data["first_name"].strip()

    def clean_last_name(self):
        return self.cleaned_data["last_name"].strip()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Un compte existe déjà avec cette adresse. Connecte-toi plutôt."
            )
        return email

    def _post_clean(self):
        super()._post_clean()
        # Validation du mot de passe avec les règles définies dans settings.py
        mot_de_passe = self.cleaned_data.get("password")
        if mot_de_passe:
            try:
                password_validation.validate_password(mot_de_passe, self.instance)
            except forms.ValidationError as erreur:
                self.add_error("password", erreur)

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.username = utilisateur.email          # l'e-mail sert d'identifiant
        utilisateur.role = Utilisateur.Role.ETUDIANT       # l'inscription libre crée un étudiant
        utilisateur.set_password(self.cleaned_data["password"])  # hachage PBKDF2
        utilisateur.consentement_le = timezone.now()
        if commit:
            utilisateur.save()
        return utilisateur


class ConnexionForm(StyleNafasMixin, AuthenticationForm):
    """Connexion par e-mail et mot de passe (formulaire de Django adapté)."""

    error_messages = {
        "invalid_login": "E-mail ou mot de passe incorrect. Vérifie ta saisie et réessaie.",
        "inactive": "Ce compte est désactivé. Contacte l'administration de l'institut.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Adresse e-mail"
        self.fields["username"].widget = forms.EmailInput(
            attrs={"autocomplete": "email", "class": "form-control", "autofocus": True}
        )
        self.fields["password"].label = "Mot de passe"
        self.fields["username"].error_messages["required"] = "Indique ton adresse e-mail."
        self.fields["password"].error_messages["required"] = "Indique ton mot de passe."

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def clean(self):
        """Ajoute le blocage temporaire après plusieurs échecs (force brute)."""
        email = self.cleaned_data.get("username")
        if email and limitation.est_bloque(email):
            # On ne vérifie même pas le mot de passe tant que le compte est bloqué
            raise forms.ValidationError(
                f"Trop de tentatives de connexion. Pour ta sécurité, réessaie dans "
                f"{limitation.DUREE_BLOCAGE // 60} minutes.",
                code="bloque",
            )
        try:
            donnees = super().clean()
        except forms.ValidationError:
            if email:
                restantes = limitation.MAX_ECHECS - limitation.enregistrer_echec(email)
                if 0 < restantes <= 2:
                    # Prévenir avant le blocage plutôt qu'après (NN/g : prévention des erreurs)
                    raise forms.ValidationError(
                        f"E-mail ou mot de passe incorrect. Encore {restantes} essai{'s' if restantes > 1 else ''} "
                        f"avant un blocage de {limitation.DUREE_BLOCAGE // 60} minutes.",
                        code="invalid_login",
                    )
            raise
        limitation.reinitialiser(email)
        return donnees


class SuppressionCompteForm(StyleNafasMixin, forms.Form):
    """Étape volontairement « inhabituelle » avant une action très grave et
    irréversible : retaper son e-mail et son mot de passe (NN/g : Confirmation Dialogs)."""

    email = forms.EmailField(label="Ton adresse e-mail",
                             error_messages={"required": "Retape ton adresse e-mail pour confirmer."})
    password = forms.CharField(label="Ton mot de passe", strip=False, widget=forms.PasswordInput(
        attrs={"autocomplete": "current-password"}),
        error_messages={"required": "Indique ton mot de passe pour confirmer."})

    def __init__(self, *args, utilisateur, **kwargs):
        self.utilisateur = utilisateur
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if email != self.utilisateur.email.lower():
            raise forms.ValidationError("Cette adresse ne correspond pas à ton compte.")
        return email

    def clean_password(self):
        mot_de_passe = self.cleaned_data["password"]
        if not self.utilisateur.check_password(mot_de_passe):
            raise forms.ValidationError("Mot de passe incorrect.")
        return mot_de_passe
