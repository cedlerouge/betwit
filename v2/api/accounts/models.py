import zoneinfo

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower


def validate_timezone(value):
    if value not in zoneinfo.available_timezones():
        raise ValidationError("Fuseau horaire inconnu.")


class User(AbstractUser):
    email = models.EmailField("adresse e-mail")
    email_verified = models.BooleanField("e-mail vérifié", default=False)
    inactivity_warned_at = models.DateTimeField(null=True, blank=True, editable=False)
    timezone = models.CharField(
        "fuseau horaire",
        max_length=64,
        default="Europe/Paris",
        validators=[validate_timezone],
    )

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="user_email_unique",
                violation_error_message="Cette adresse e-mail est déjà utilisée.",
            ),
            models.UniqueConstraint(
                Lower("username"),
                name="user_username_unique",
                violation_error_message="Ce pseudo est déjà utilisé.",
            ),
        ]

    @property
    def can_enter_results(self):
        """Mêmes droits que pour modifier un match dans l'admin."""
        return self.is_staff and self.has_perm("competitions.change_match")
