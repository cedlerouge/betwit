"""Suppression des comptes inactifs."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from . import emails
from .models import User


def _inactive():
    """Joueurs sans connexion depuis 2 ans. Une session dure 14 jours : jouer oblige à se connecter.

    Les organisateurs ne sont jamais concernés.
    """
    limit = timezone.now() - timedelta(days=settings.INACTIVITY_DAYS)
    return User.objects.alias(last_seen=Coalesce("last_login", "date_joined")).filter(
        last_seen__lt=limit, is_staff=False, is_superuser=False
    )


def warn_inactive_users():
    """Prévient chaque joueur une fois. Un envoi raté sera retenté le lendemain."""
    # Revenu depuis un ancien avertissement, puis de nouveau inactif : on prévient encore.
    to_warn = _inactive().filter(
        Q(inactivity_warned_at=None) | Q(inactivity_warned_at__lt=F("last_login"))
    )
    count = 0
    for user in to_warn:
        if not emails.send_inactivity_warning(user):
            break  # Le serveur d'e-mails ne répond pas : inutile d'insister.
        User.objects.filter(pk=user.pk).update(inactivity_warned_at=timezone.now())
        count += 1
    return count


def delete_inactive_users():
    """Supprime les joueurs prévenus depuis 30 jours et toujours pas revenus."""
    limit = timezone.now() - timedelta(days=settings.INACTIVITY_NOTICE_DAYS)
    expired = (
        _inactive()
        .filter(inactivity_warned_at__lt=limit)
        .exclude(last_login__gt=F("inactivity_warned_at"))
    )
    count = 0
    for pk in list(expired.values_list("pk", flat=True)):
        with transaction.atomic():
            # Relu sous verrou : le joueur a pu se connecter entre-temps.
            user = expired.select_for_update().filter(pk=pk).first()
            if user:
                user.delete()
                count += 1
    return count
