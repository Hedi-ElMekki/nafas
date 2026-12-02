"""Routes du chatbot (préfixe : /parler/)."""

from django.urls import path

from . import views

app_name = "chatbot"

urlpatterns = [
    path("", views.conversation, name="conversation"),
    path("envoyer/", views.envoyer, name="envoyer"),
    path("effacer/", views.effacer, name="effacer"),
]
