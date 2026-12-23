from django.conf import settings
from django.contrib import admin
from django.db import connection
from django.http import HttpResponse, JsonResponse
from rest_framework.throttling import SimpleRateThrottle


def health(request):
    """Répond si l'API et sa base fonctionnent."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return HttpResponse("ok", content_type="text/plain")


def legal(request):
    return JsonResponse(settings.LEGAL)


class LoginThrottle(SimpleRateThrottle):
    """Même compteur que la connexion des joueurs."""

    scope = "login"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


def admin_login(request):
    if request.method == "POST" and not LoginThrottle().allow_request(request, None):
        return HttpResponse(
            "Trop de tentatives. Réessayez dans une minute.",
            status=429,
            content_type="text/plain; charset=utf-8",
        )
    return admin.site.login(request)
