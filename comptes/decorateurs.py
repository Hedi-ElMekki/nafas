"""
Contrôle d'accès par rôle.

Usage :
    @role_requis("etudiant")
    def ma_vue(request): ...

Un visiteur non connecté est renvoyé vers la page de connexion ; un
utilisateur connecté qui n'a pas le bon rôle reçoit une erreur 403.
"""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_requis(*roles):
    def decorateur(vue):
        @wraps(vue)
        @login_required
        def vue_protegee(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return vue(request, *args, **kwargs)
        return vue_protegee
    return decorateur
