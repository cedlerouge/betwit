"""Vie d'une équipe d'amis. Le propriétaire en est toujours membre."""

from django.db import transaction

from .emails import notify_join_request
from .models import Circle, JoinRequest, Membership, new_invite_code


class CircleError(ValueError):
    """Action impossible sur l'équipe."""


def _lock(circle):
    return Circle.objects.select_for_update().get(pk=circle.pk)


@transaction.atomic
def create_circle(owner, name):
    circle = Circle.objects.create(owner=owner, name=name)
    Membership.objects.create(circle=circle, user=owner)
    return circle


def request_to_join(user, circle):
    with transaction.atomic():
        circle = _lock(circle)
        if circle.memberships.filter(user=user).exists():
            raise CircleError("Vous êtes déjà membre de cette équipe.")
        join_request, created = JoinRequest.objects.get_or_create(user=user, circle=circle)
    if created:  # Hors transaction : l'envoi peut être lent
        notify_join_request(join_request)
    return join_request


@transaction.atomic
def accept_request(join_request):
    circle = _lock(join_request.circle)
    membership, _ = Membership.objects.get_or_create(
        circle=circle, user=join_request.user
    )
    join_request.delete()
    return membership


@transaction.atomic
def remove_member(circle, user):
    """Départ ou retrait. Si le propriétaire part, le plus ancien membre hérite."""
    circle = _lock(circle)
    circle.memberships.filter(user=user).delete()
    if circle.owner_id != user.pk:
        return
    heir = circle.memberships.first()
    if heir:
        circle.owner = heir.user
        circle.save(update_fields=["owner"])
    else:
        circle.delete()


def renew_invite_code(circle):
    """L'ancien lien cesse de fonctionner ; les demandes en attente restent."""
    circle.invite_code = new_invite_code()
    circle.save(update_fields=["invite_code"])
