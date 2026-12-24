from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import CanEnterResults, EmailVerified
from circles.models import Circle
from competitions.models import Competition, Match, Nation
from competitions.stats import match_stats

from . import services
from .models import MatchBet, RankingBet
from .serializers import (
    CompetitionSerializer,
    LeaderboardRowSerializer,
    MatchBetSerializer,
    MatchSerializer,
    NationSerializer,
    PlayerMatchBetSerializer,
    ProgressSerializer,
    RankingBetInputSerializer,
    RankingBetSerializer,
    ResultSerializer,
    StandingSerializer,
)


class BetsClosed(APIException):
    status_code = status.HTTP_409_CONFLICT


def save(function, *args, **kwargs):
    """Traduit les refus des services en réponses de l'API."""
    try:
        return function(*args, **kwargs)
    except services.BetClosed as error:
        raise BetsClosed(str(error)) from error
    except (services.BetError, services.ResultError) as error:
        raise ValidationError(str(error)) from error


def requested_circle(request):
    """Équipe du paramètre `circle`, dont le joueur doit être membre."""
    value = request.query_params.get("circle")
    if value is None:
        return None
    if not value.isdecimal():
        raise ValidationError({"circle": ["Équipe invalide."]})
    return get_object_or_404(Circle, pk=value, memberships__user=request.user)


class Pagination(PageNumberPagination):
    page_size = 50


def paginated(view, rows, serializer_class):
    paginator = Pagination()
    page = paginator.paginate_queryset(rows, view.request, view=view)
    return paginator.get_paginated_response(serializer_class(page, many=True).data)


def of_circle(bets, circle):
    return bets if circle is None else bets.filter(user__memberships__circle=circle)


class CompetitionListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        competitions = Competition.objects.all()
        return Response(CompetitionSerializer(competitions, many=True).data)


class CompetitionDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        matches = competition.matches.all()
        nations = Nation.objects.filter(
            Q(pk__in=matches.values("home")) | Q(pk__in=matches.values("away"))
        )
        return Response(
            {
                **CompetitionSerializer(competition).data,
                "nations": NationSerializer(nations, many=True).data,
            }
        )


class MatchMixin:
    def matches(self):
        matches = Match.objects.select_related("home", "away")
        if self.request.user.is_authenticated:
            mine = MatchBet.objects.filter(user=self.request.user)
            matches = matches.prefetch_related(Prefetch("bets", mine, to_attr="my_bets"))
        return matches

    def serialize(self, matches, **kwargs):
        return MatchSerializer(matches, context={"now": timezone.now()}, **kwargs).data


class MatchListView(MatchMixin, APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        get_object_or_404(Competition, pk=pk)
        return Response(self.serialize(self.matches().filter(competition=pk), many=True))


class MatchDetailView(MatchMixin, APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        return Response(self.serialize(get_object_or_404(self.matches(), pk=pk)))


class MatchStatsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        return Response(match_stats(get_object_or_404(Match, pk=pk)))


class MyMatchBetView(APIView):
    permission_classes = [EmailVerified]

    def put(self, request, pk):
        match = get_object_or_404(Match, pk=pk)
        serializer = MatchBetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bet = save(services.save_match_bet, request.user, match, **serializer.validated_data)
        return Response(MatchBetSerializer(bet).data)


class MatchResultView(APIView):
    permission_classes = [CanEnterResults]

    def put(self, request, pk):
        match = get_object_or_404(Match, pk=pk)
        serializer = ResultSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        save(services.enter_result, match, **serializer.validated_data)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MatchBetListView(APIView):
    """Paris de tous les joueurs, une fois le match commencé."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        match = get_object_or_404(Match, pk=pk)
        if not match.bets_visible(timezone.now()):
            raise PermissionDenied("Les paris sont visibles après le coup d'envoi.")
        bets = of_circle(match.bets.select_related("user"), requested_circle(request))
        return paginated(self, bets.order_by("user__username"), PlayerMatchBetSerializer)


class MyRankingBetView(APIView):
    permission_classes = [EmailVerified]

    def get(self, request, pk):
        bet = get_object_or_404(RankingBet, competition=pk, user=request.user)
        return Response(RankingBetSerializer(bet).data)

    def put(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        serializer = RankingBetInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        ids = data.pop("nations")
        found = Nation.objects.in_bulk(ids)
        if len(found) != len(set(ids)):
            raise ValidationError({"nations": ["Nation inconnue."]})
        nations = [found[pk] for pk in ids]
        bet = save(services.save_ranking_bet, request.user, competition, nations, **data)
        return Response(RankingBetSerializer(bet).data)


class RankingBetListView(APIView):
    """Classements pronostiqués par tous, une fois la compétition commencée."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        if not competition.bets_visible(timezone.now()):
            raise PermissionDenied("Les paris sont visibles après le premier coup d'envoi.")
        bets = of_circle(
            competition.ranking_bets.select_related("user").prefetch_related("lines"),
            requested_circle(request),
        )
        return paginated(self, bets.order_by("user__username"), RankingBetSerializer)


class StandingsView(APIView):
    """Classement sportif des nations."""

    permission_classes = [AllowAny]

    def get(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        table = services.competition_standings(competition)
        return Response(StandingSerializer(table, many=True).data)


class LeaderboardView(APIView):
    """Classement des joueurs, avec la ligne du joueur connecté dans `me`."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        rows = services.leaderboard_with_changes(competition, requested_circle(request))
        mine = next((row for row in rows if row.user == request.user), None)
        response = paginated(self, rows, LeaderboardRowSerializer)
        response.data["me"] = mine and LeaderboardRowSerializer(mine).data
        return response


class ProgressView(APIView):
    """Points match par match du groupe, pour les courbes d'évolution."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        competition = get_object_or_404(Competition, pk=pk)
        data = services.progress(competition, request.user, requested_circle(request))
        return Response(ProgressSerializer(data).data)
