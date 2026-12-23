from django.conf import settings

from accounts.emails import send


def notify_join_request(join_request):
    """Prévient le propriétaire qu'une demande attend sa décision."""
    circle = join_request.circle
    send(
        circle.owner,
        "Nouvelle demande pour votre équipe",
        f"Bonjour {circle.owner.username},\n\n"
        f"{join_request.user.username} souhaite rejoindre « {circle.name} ».\n"
        "Acceptez ou refusez sa demande :\n"
        f"{settings.FRONTEND_URL}/circles/{circle.pk}/requests",
    )
