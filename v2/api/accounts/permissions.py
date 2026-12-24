from rest_framework.permissions import IsAuthenticated


class CanEnterResults(IsAuthenticated):
    message = "Réservé aux organisateurs."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.can_enter_results


class EmailVerified(IsAuthenticated):
    message = "Vérifiez d'abord votre adresse e-mail."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.email_verified
