"""Routes du planning (préfixe : /planning/)."""

from django.urls import path

from . import views

app_name = "planning"

urlpatterns = [
    path("", views.semaine, name="semaine"),
]
