from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User

MAX_USERNAME = 30


def check_password_strength(password, user):
    try:
        validate_password(password, user)
    except DjangoValidationError as error:
        raise serializers.ValidationError({"password": error.messages}) from error


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "email_verified", "timezone", "can_enter_results"]
        read_only_fields = ["username", "email", "email_verified"]


class RegisterSerializer(serializers.ModelSerializer):
    # Sans « @ », qui rendrait la connexion ambiguë, ni « . », qu'une messagerie
    # transformerait en lien : le pseudo figure dans les e-mails envoyés.
    username = serializers.RegexField(
        r"^[\w-]+\Z",
        max_length=MAX_USERNAME,
        error_messages={"invalid": "Utilisez seulement des lettres, des chiffres, « - » et « _ »."},
    )
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ["username", "email", "password", "timezone"]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Ce pseudo est déjà utilisé.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Cette adresse e-mail est déjà utilisée.")
        return value

    def validate(self, attrs):
        check_password_strength(
            attrs["password"], User(username=attrs["username"], email=attrs["email"])
        )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254)
    password = serializers.CharField(trim_whitespace=False)


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField()


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class PasswordSerializer(serializers.Serializer):
    password = serializers.CharField(trim_whitespace=False)
