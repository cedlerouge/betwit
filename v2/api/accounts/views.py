from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import emails
from .models import User
from .serializers import (
    EmailSerializer,
    LoginSerializer,
    MeSerializer,
    PasswordResetSerializer,
    PasswordSerializer,
    RegisterSerializer,
    TokenSerializer,
    check_password_strength,
)


def read(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


@method_decorator(csrf_protect, name="dispatch")
class PublicView(APIView):
    """Vue sans connexion. DRF n'y contrôle pas le CSRF, d'où csrf_protect."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Dépose le cookie CSRF, à renvoyer dans l'en-tête X-CSRFToken."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(PublicView):
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = serializer.save()
        except IntegrityError as error:  # Deux inscriptions simultanées
            raise ValidationError("Ce pseudo ou cet e-mail est déjà utilisé.") from error
        emails.send_verification(user)
        login(request, user)
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(PublicView):
    throttle_scope = "login"

    def post(self, request):
        data = read(LoginSerializer, request)
        identifier = data["identifier"]
        field = "email" if "@" in identifier else "username"
        found = User.objects.filter(**{f"{field}__iexact": identifier}).first()
        user = authenticate(
            request,
            username=found.username if found else identifier,
            password=data["password"],
        )
        if user is None:
            raise ValidationError("Identifiant ou mot de passe incorrect.")
        login(request, user)
        return Response(MeSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerifyEmailView(PublicView):
    throttle_scope = "token"

    def post(self, request):
        data = read(TokenSerializer, request)
        try:
            payload = emails.read_verification_token(data["token"])
        except signing.BadSignature as error:
            raise ValidationError("Lien invalide ou expiré.") from error
        updated = User.objects.filter(pk=payload["id"], email=payload["email"]).update(
            email_verified=True
        )
        if not updated:
            raise ValidationError("Lien invalide ou expiré.")
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResendVerificationView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email"

    def post(self, request):
        if not request.user.email_verified:
            emails.send_verification(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetView(PublicView):
    throttle_scope = "email"

    def post(self, request):
        """Même réponse que le compte existe ou non."""
        data = read(EmailSerializer, request)
        user = User.objects.filter(email__iexact=data["email"], is_active=True).first()
        if user:
            emails.send_password_reset(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetConfirmView(PublicView):
    throttle_scope = "token"

    def post(self, request):
        data = read(PasswordResetSerializer, request)
        try:
            user = User.objects.get(pk=urlsafe_base64_decode(data["uid"]).decode())
        except (ValueError, OverflowError, User.DoesNotExist):
            user = None
        if user is None or not default_token_generator.check_token(user, data["token"]):
            raise ValidationError("Lien invalide ou expiré.")
        check_password_strength(data["password"], user)
        user.set_password(data["password"])
        # Le lien reçu par e-mail prouve que l'adresse est la sienne.
        user.email_verified = True
        user.save(update_fields=["password", "email_verified"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        serializer = MeSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class DeleteAccountView(APIView):
    """Supprime le compte et ses paris, après confirmation du mot de passe."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        data = read(PasswordSerializer, request)
        user = request.user
        if not user.check_password(data["password"]):
            raise ValidationError({"password": ["Mot de passe incorrect."]})
        logout(request)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
