import secrets

from django.conf import settings
from django.db import models


def new_invite_code():
    return secrets.token_urlsafe(9)


class Circle(models.Model):
    """Équipe d'amis. Nommée Circle pour ne pas la confondre avec auth.Group."""

    name = models.CharField("nom", max_length=50)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_circles"
    )
    invite_code = models.CharField(
        max_length=20, unique=True, default=new_invite_code, editable=False
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="Membership", related_name="circles"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "équipe d'amis"
        verbose_name_plural = "équipes d'amis"

    def __str__(self):
        return self.name


class Membership(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    circle = models.ForeignKey(
        Circle, on_delete=models.CASCADE, related_name="memberships"
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "circle"], name="one_membership"),
        ]
