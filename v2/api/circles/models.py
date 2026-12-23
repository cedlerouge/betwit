import secrets

from django.conf import settings
from django.db import models


def new_invite_code():
    return secrets.token_urlsafe(9)


def transfer_ownership(collector, field, circles, using):
    """on_delete : confie chaque équipe à son plus ancien membre restant.

    Sans autre membre, l'équipe est supprimée. Agir ici couvre toutes les
    suppressions de compte, y compris groupées dans l'admin.
    """
    leaving = [user.pk for user in collector.data.get(field.remote_field.model, ())]
    for circle in circles:
        heir = (
            Membership.objects.using(using)
            .filter(circle_id=circle.pk)
            .exclude(user__in=leaving)
            .first()
        )
        if heir:
            collector.add_field_update(field, heir.user_id, [circle])
        else:
            collector.collect([circle], source=field.remote_field.model, source_attr=field.name)


class Circle(models.Model):
    """Équipe d'amis. Nommée Circle pour ne pas la confondre avec auth.Group."""

    name = models.CharField("nom", max_length=50)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=transfer_ownership, related_name="owned_circles"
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
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name="memberships")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["joined_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "circle"], name="one_membership"),
        ]

    def __str__(self):
        return f"{self.user} : {self.circle}"


class JoinRequest(models.Model):
    """Demande en attente de la décision du propriétaire."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="join_requests"
    )
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name="join_requests")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "circle"], name="one_join_request"),
        ]

    def __str__(self):
        return f"{self.user} : {self.circle}"
