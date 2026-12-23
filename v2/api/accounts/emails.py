"""E-mails envoyés aux joueurs."""

import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)
SALT = "accounts.verify-email"


def send(user, subject, body):
    """Un envoi raté est journalisé et renvoie False : le joueur peut le redemander."""
    try:
        send_mail(subject, body, None, [user.email])
    except OSError:
        logger.exception("Envoi d'e-mail impossible pour le compte %s", user.pk)
        return False
    return True


def make_verification_token(user):
    return signing.dumps({"id": user.pk, "email": user.email}, salt=SALT)


def read_verification_token(token):
    """Renvoie {"id", "email"} ou lève signing.BadSignature."""
    return signing.loads(token, salt=SALT, max_age=settings.EMAIL_VERIFICATION_MAX_AGE)


def send_verification(user):
    link = f"{settings.FRONTEND_URL}/verify-email?token={make_verification_token(user)}"
    send(
        user,
        "Confirmez votre adresse e-mail",
        f"Bonjour {user.username},\n\n"
        f"Confirmez votre adresse pour commencer à parier sur Betwit :\n{link}\n\n"
        "Ce lien est valable 3 jours. Si vous n'avez pas créé de compte, ignorez ce message.",
    )


def send_password_reset(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    send(
        user,
        "Réinitialisez votre mot de passe",
        f"Bonjour {user.username},\n\n"
        "Choisissez un nouveau mot de passe Betwit :\n"
        f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}\n\n"
        "Si vous n'avez rien demandé, ignorez ce message.",
    )


def send_inactivity_warning(user):
    return send(
        user,
        "Votre compte Betwit va être supprimé",
        f"Bonjour {user.username},\n\n"
        "Vous ne vous êtes pas connecté à Betwit depuis 2 ans. Votre compte et vos paris seront "
        f"supprimés dans {settings.INACTIVITY_NOTICE_DAYS} jours.\n\n"
        f"Pour les garder, il suffit de vous connecter :\n{settings.FRONTEND_URL}/login",
    )
