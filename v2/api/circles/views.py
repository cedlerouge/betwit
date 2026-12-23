from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import EmailVerified

from . import services
from .models import Circle, JoinRequest
from .serializers import CircleSerializer, JoinRequestSerializer

NO_CONTENT = status.HTTP_204_NO_CONTENT


class CircleView(APIView):
    """Une équipe dont on n'est pas membre répond 404."""

    permission_classes = [EmailVerified]

    def circles(self):
        return (
            Circle.objects.filter(memberships__user=self.request.user)
            .select_related("owner")
            .prefetch_related("memberships__user")
            .order_by("name", "pk")
        )

    def circle(self, pk):
        return get_object_or_404(self.circles(), pk=pk)

    def owned_circle(self, pk):
        circle = self.circle(pk)
        if circle.owner_id != self.request.user.pk:
            raise PermissionDenied("Action réservée au propriétaire de l'équipe.")
        return circle

    def serialize(self, circles, **kwargs):
        return CircleSerializer(circles, context={"request": self.request}, **kwargs)


class CircleListView(CircleView):
    def get(self, request):
        return Response(self.serialize(self.circles(), many=True).data)

    def post(self, request):
        serializer = CircleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        circle = services.create_circle(request.user, serializer.validated_data["name"])
        return Response(self.serialize(circle).data, status=status.HTTP_201_CREATED)


class CircleDetailView(CircleView):
    def get(self, request, pk):
        return Response(self.serialize(self.circle(pk)).data)

    def patch(self, request, pk):
        serializer = self.serialize(self.owned_circle(pk), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class InviteCodeView(CircleView):
    def post(self, request, pk):
        circle = self.owned_circle(pk)
        services.renew_invite_code(circle)
        return Response({"invite_code": circle.invite_code})


class MemberView(CircleView):
    def delete(self, request, pk, user_id):
        """Quitter l'équipe, ou en retirer un membre si on en est propriétaire."""
        leaving = user_id == request.user.pk
        circle = self.circle(pk) if leaving else self.owned_circle(pk)
        membership = get_object_or_404(circle.memberships, user_id=user_id)
        services.remove_member(circle, membership.user)
        return Response(status=NO_CONTENT)


class JoinRequestListView(CircleView):
    def get(self, request, pk):
        requests = self.owned_circle(pk).join_requests.select_related("user")
        return Response(JoinRequestSerializer(requests, many=True).data)


class JoinRequestView(CircleView):
    def join_request(self, pk, request_id):
        return get_object_or_404(JoinRequest, circle=self.owned_circle(pk), pk=request_id)

    def post(self, request, pk, request_id):
        """Accepter la demande."""
        services.accept_request(self.join_request(pk, request_id))
        return Response(status=NO_CONTENT)

    def delete(self, request, pk, request_id):
        """Refuser la demande."""
        self.join_request(pk, request_id).delete()
        return Response(status=NO_CONTENT)


class InvitationView(APIView):
    """Page ouverte par le lien d'invitation."""

    permission_classes = [EmailVerified]
    throttle_scope = "join"

    def get_throttles(self):
        # Chaque demande envoie un e-mail au propriétaire.
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get(self, request, code):
        circle = get_object_or_404(Circle.objects.select_related("owner"), invite_code=code)
        if circle.memberships.filter(user=request.user).exists():
            state = "member"
        elif circle.join_requests.filter(user=request.user).exists():
            state = "pending"
        else:
            state = "none"
        return Response(
            {"name": circle.name, "owner": circle.owner.username, "state": state}
        )

    def post(self, request, code):
        circle = get_object_or_404(Circle, invite_code=code)
        try:
            services.request_to_join(request.user, circle)
        except services.CircleError as error:
            raise ValidationError(str(error)) from error
        return Response({"state": "pending"}, status=status.HTTP_202_ACCEPTED)
