"""Validation côté serveur des messages envoyés à Galet."""

from django import forms

from .moteur import LONGUEUR_MAX


class MessageForm(forms.Form):
    texte = forms.CharField(
        max_length=LONGUEUR_MAX,
        strip=True,
        error_messages={
            "required": "Écris un message avant de l'envoyer.",
            "max_length": f"Ton message est trop long : {LONGUEUR_MAX} caractères au maximum. Tu peux le découper en plusieurs.",
        },
    )
