"""Enregistrement des paris et calcul des points en base.

Les règles elles-mêmes sont dans le paquet `scoring`.
"""

from dataclasses import dataclass, replace
from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.utils import timezone

from accounts.models import User
from competitions.models import Competition, Match
from scoring import (
    Bonus,
    FixtureResult,
    MatchScore,
    Outcome,
    match_odds,
    ranking_points,
    score_bet,
    standings,
)

from .models import MatchBet, RankingBet, RankingBetLine


class BetError(ValueError):
    """Pari invalide."""


class BetClosed(BetError):
    """Pari envoyé trop tard."""


def _check_verified(user):
    if not user.email_verified:
        raise BetError("Vérifiez votre adresse e-mail avant de parier.")


@transaction.atomic
def save_match_bet(
    user,
    match,
    prediction: MatchScore,
    surprise_accepted=False,
    home_bonus="",
    away_bonus="",
    now=None,
):
    """Crée ou modifie le pari de `user`, jusqu'au coup d'envoi."""
    _check_verified(user)
    match = Match.objects.select_for_update().get(pk=match.pk)
    if not match.is_open(now or timezone.now()):
        raise BetClosed("Les paris sont fermés pour ce match.")
    if surprise_accepted and not match.surprise_text:
        raise BetError("Ce match n'a pas de pari surprise.")
    bet, _ = MatchBet.objects.update_or_create(
        user=user,
        match=match,
        defaults={
            "home_score": prediction.home_score,
            "away_score": prediction.away_score,
            "home_tries": prediction.home_tries,
            "away_tries": prediction.away_tries,
            "home_bonus": home_bonus,
            "away_bonus": away_bonus,
            "surprise_accepted": surprise_accepted,
        },
    )
    return bet


@transaction.atomic
def save_ranking_bet(
    user, competition, nations, grand_slam=False, lost_every_match=False, now=None
):
    """Crée ou modifie le classement pronostiqué, jusqu'au premier coup d'envoi."""
    _check_verified(user)
    competition = Competition.objects.select_for_update().get(pk=competition.pk)
    deadline = competition.ranking_deadline
    if deadline is None or (now or timezone.now()) >= deadline:
        raise BetClosed("Les paris sur le classement sont fermés.")

    pairs = competition.matches.values_list("home_id", "away_id")
    expected = {nation_id for pair in pairs for nation_id in pair}
    ids = [nation.pk for nation in nations]
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise BetError("Classez chaque nation de la compétition exactement une fois.")

    bet, _ = RankingBet.objects.update_or_create(
        user=user,
        competition=competition,
        defaults={"grand_slam": grand_slam, "lost_every_match": lost_every_match},
    )
    bet.lines.all().delete()
    RankingBetLine.objects.bulk_create(
        RankingBetLine(bet=bet, nation_id=pk, position=position)
        for position, pk in enumerate(ids, start=1)
    )
    return bet


def visible_odds(match, now):
    """Cotes par issue, ou None avant le coup d'envoi et sans aucun pari.

    Entre le coup d'envoi et le résultat, les paris sont fermés : les cotes
    calculées ici sont celles que settle_match enregistrera.
    """
    if not match.bets_visible(now) or match.status == Match.Status.CANCELLED:
        return None
    if match.odds_home is not None:
        return match.odds
    return match_odds(bet.prediction for bet in match.bets.all()) or None


def score(match, bet):
    """Points d'un pari et leur détail, pour un match terminé dont la cote est figée."""
    return score_bet(
        bet.prediction,
        match.result,
        match.odds[match.result.outcome],
        match.surprise,
        bet.surprise_accepted,
        Bonus(bet.home_bonus),
        Bonus(bet.away_bonus),
    )


@transaction.atomic
def settle_match(match):
    """Recalcule les points d'un match. Peut être relancé sans doublon.

    Un match prévu ou annulé n'a ni cote ni points.
    """
    match = Match.objects.select_for_update().get(pk=match.pk)
    bets = list(match.bets.all())

    if match.status == Match.Status.FINISHED:
        if match.odds_home is None and bets:
            _store_odds(match, match_odds(bet.prediction for bet in bets))
        for bet in bets:
            scored = score(match, bet)
            bet.points = scored.points
            bet.outcome_correct = scored.outcome_correct
            bet.gap_exact = scored.gap_exact
    else:
        _store_odds(match, {})
        for bet in bets:
            bet.points = None
            bet.outcome_correct = False
            bet.gap_exact = False

    MatchBet.objects.bulk_update(bets, ["points", "outcome_correct", "gap_exact"])


def _store_odds(match, odds):
    match.odds_home = odds.get(Outcome.HOME)
    match.odds_draw = odds.get(Outcome.DRAW)
    match.odds_away = odds.get(Outcome.AWAY)
    match.save(update_fields=["odds_home", "odds_draw", "odds_away"])


class ResultError(ValueError):
    """Résultat refusé."""


@transaction.atomic
def enter_result(match, result: MatchScore, surprise_happened=None, now=None):
    """Enregistre ou corrige le résultat d'un match, puis recalcule les points."""
    match = Match.objects.select_for_update().get(pk=match.pk)
    if match.status == Match.Status.CANCELLED:
        raise ResultError("Ce match est annulé.")
    if (now or timezone.now()) < match.kickoff:
        raise ResultError("Le match n'a pas encore commencé.")
    if match.surprise_text and surprise_happened is None:
        raise ResultError("Indiquez si le pari surprise s'est réalisé.")
    match.status = Match.Status.FINISHED
    match.home_score, match.away_score = result.home_score, result.away_score
    match.home_tries, match.away_tries = result.home_tries, result.away_tries
    match.surprise_happened = surprise_happened if match.surprise_text else None
    match.save()
    settle_match(match)
    settle_rankings(match.competition)


def competition_standings(competition):
    """Classement des nations, sur les seuls matchs terminés de la compétition."""
    finished = competition.matches.filter(status=Match.Status.FINISHED)
    return standings(
        FixtureResult(match.home, match.away, match.result)
        for match in finished.select_related("home", "away")
    )


@transaction.atomic
def settle_rankings(competition):
    """Calcule les paris de classement une fois tous les matchs joués."""
    bets = list(competition.ranking_bets.prefetch_related("lines__nation"))
    pending = competition.matches.filter(status=Match.Status.SCHEDULED).exists()
    final = [] if pending else competition_standings(competition)
    nations = {standing.nation for standing in final}

    for bet in bets:
        predicted = [line.nation for line in bet.lines.all()]
        # Une nation dont tous les matchs sont annulés empêche tout classement.
        if final and set(predicted) == nations:
            bet.points = ranking_points(predicted, final, bet.grand_slam, bet.lost_every_match)
        else:
            bet.points = None
    RankingBet.objects.bulk_update(bets, ["points"])


@dataclass(frozen=True)
class LeaderboardRow:
    rank: int
    user: User
    points: Decimal
    correct_outcomes: int
    exact_gaps: int
    previous_rank: int | None = None


def leaderboard(competition, circle=None, before=None):
    """Classement des joueurs, ou des membres d'une équipe d'amis.

    Égalité : bonnes issues, puis écarts exacts. Sinon, même rang.
    `before` : le dernier match, pour obtenir le classement qui le précédait.
    """
    settled = Q(match__competition=competition, points__isnull=False)
    ranking_bets = competition.ranking_bets.filter(points__isnull=False)
    if before is not None:
        settled &= ~Q(match=before)
        # Ces points n'arrivent qu'une fois le dernier match joué.
        ranking_bets = ranking_bets.none()
    match_totals = {
        row["user"]: row
        for row in MatchBet.objects.filter(settled)
        .values("user")
        .annotate(
            total=Sum("points"),
            correct=Count("pk", filter=Q(outcome_correct=True)),
            exact=Count("pk", filter=Q(gap_exact=True)),
        )
    }
    ranking_totals = dict(ranking_bets.values_list("user", "points"))

    if circle is not None:
        users = User.objects.filter(memberships__circle=circle)
    else:
        users = User.objects.filter(pk__in=match_totals.keys() | ranking_totals.keys())

    entries = []
    for user in users:
        totals = match_totals.get(user.pk, {"total": 0, "correct": 0, "exact": 0})
        points = Decimal(totals["total"]) + ranking_totals.get(user.pk, 0)
        entries.append(((points, totals["correct"], totals["exact"]), user))
    entries.sort(key=lambda entry: (*(-value for value in entry[0]), entry[1].username))

    rows = []
    previous = None
    for index, (key, user) in enumerate(entries, start=1):
        rank = rows[-1].rank if key == previous else index
        rows.append(LeaderboardRow(rank, user, *key))
        previous = key
    return rows


def leaderboard_with_changes(competition, circle=None):
    """Classement complété du rang de chacun avant le dernier match joué.

    Ce rang reste vide après un seul match, ou pour un joueur qui n'était pas classé.
    """
    rows = leaderboard(competition, circle)
    finished = competition.matches.filter(status=Match.Status.FINISHED)
    latest = finished.order_by("-kickoff", "-pk")[:2]
    if len(latest) < 2:
        return rows
    ranks = {row.user.pk: row.rank for row in leaderboard(competition, circle, latest[0])}
    return [replace(row, previous_rank=ranks.get(row.user.pk)) for row in rows]


# Au-delà, les courbes ne se lisent plus et la réponse grossit inutilement.
PROGRESS_PLAYERS = 10


def progress(competition, user, circle=None):
    """Points match par match, pour suivre l'évolution d'un groupe.

    Joueurs : les premiers du classement, toujours complétés par `user`.
    `average` porte sur tous les paris du groupe, `ranking` sur le classement final.
    """
    rows = leaderboard(competition, circle)
    shown = [
        row for index, row in enumerate(rows) if index < PROGRESS_PLAYERS or row.user.pk == user.pk
    ]
    matches = list(
        competition.matches.filter(status=Match.Status.FINISHED)
        .select_related("home", "away")
        .order_by("kickoff", "pk")
    )
    bets = MatchBet.objects.filter(match__in=matches, points__isnull=False)
    if circle is not None:
        bets = bets.filter(user__memberships__circle=circle)
    averages = {
        row["match"]: row["average"]
        for row in bets.values("match").order_by().annotate(average=Avg("points"))
    }
    users = [row.user.pk for row in shown]
    points = {
        (user_id, match_id): value
        for user_id, match_id, value in bets.filter(user__in=users).values_list(
            "user", "match", "points"
        )
    }
    ranking = dict(
        competition.ranking_bets.filter(user__in=users, points__isnull=False).values_list(
            "user", "points"
        )
    )
    return {
        "matches": [{"match": match, "average": averages.get(match.pk)} for match in matches],
        "players": [
            {
                "username": row.user.username,
                "points": [points.get((row.user.pk, match.pk)) for match in matches],
                "ranking": ranking.get(row.user.pk),
            }
            for row in shown
        ],
    }
