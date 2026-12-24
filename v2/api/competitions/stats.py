"""Statistiques d'aide au pari, tirées des seuls matchs terminés avant celui-ci."""

from django.db.models import Q

from .models import Match

RECENT = 5


def _summary(match):
    return {
        "id": match.pk,
        "kickoff": match.kickoff,
        "home": match.home.name,
        "away": match.away.name,
        "home_score": match.home_score,
        "away_score": match.away_score,
        "home_tries": match.home_tries,
        "away_tries": match.away_tries,
    }


def _average(values):
    return round(sum(values) / len(values), 1) if values else None


def _form(played, nation_id):
    recent = list(played.filter(Q(home=nation_id) | Q(away=nation_id))[:RECENT])
    # Points marqués, points encaissés, essais marqués
    sides = [
        (m.home_score, m.away_score, m.home_tries)
        if m.home_id == nation_id
        else (m.away_score, m.home_score, m.away_tries)
        for m in recent
    ]
    return {
        "matches": [_summary(m) for m in recent],
        "scored": _average([s[0] for s in sides]),
        "conceded": _average([s[1] for s in sides]),
        "tries": _average([s[2] for s in sides]),
    }


def match_stats(match):
    played = (
        Match.objects.filter(status=Match.Status.FINISHED, kickoff__lt=match.kickoff)
        .select_related("home", "away")
        .order_by("-kickoff", "-id")
    )
    pair = [match.home_id, match.away_id]
    meetings = list(played.filter(home__in=pair, away__in=pair))
    # Vainqueur de chaque confrontation, None pour un nul.
    winners = [
        None
        if m.home_score == m.away_score
        else (m.home_id if m.home_score > m.away_score else m.away_id)
        for m in meetings
    ]
    return {
        "home": _form(played, match.home_id),
        "away": _form(played, match.away_id),
        "meetings": {
            "since": meetings[-1].kickoff.year if meetings else None,
            "home_wins": winners.count(match.home_id),
            "draws": winners.count(None),
            "away_wins": winners.count(match.away_id),
            "matches": [_summary(m) for m in meetings[:RECENT]],
        },
    }
