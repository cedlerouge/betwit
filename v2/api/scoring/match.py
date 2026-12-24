"""Cote et points d'un pari de match."""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

CENT = Decimal("0.01")
POINTS_PER_TRY = 5
CLOSE_GAP = 5
OFFENSIVE_BONUS_TRIES = 4
DEFENSIVE_BONUS_GAP = 7


class Outcome(Enum):
    HOME = "home"
    DRAW = "draw"
    AWAY = "away"


class Bonus(Enum):
    """Bonus du rugby sur lequel on parie pour une équipe."""

    NONE = ""
    OFFENSIVE = "offensive"
    DEFENSIVE = "defensive"


# Gain et perte. Le défensif, deux fois plus rare, rapporte plus : docs/etude-bonus.md.
BONUS_STAKES = {Bonus.OFFENSIVE: (2, 2), Bonus.DEFENSIVE: (4, 1)}


def offensive_bonus(tries: int) -> bool:
    return tries >= OFFENSIVE_BONUS_TRIES


def defensive_bonus(scored: int, conceded: int) -> bool:
    return 0 < conceded - scored <= DEFENSIVE_BONUS_GAP


def bonus_points(bonus: Bonus, scored: int, conceded: int, tries: int) -> int:
    """Points du pari de bonus sur une équipe, d'après son résultat réel."""
    if bonus is Bonus.NONE:
        return 0
    gain, loss = BONUS_STAKES[bonus]
    offensive = bonus is Bonus.OFFENSIVE
    obtained = offensive_bonus(tries) if offensive else defensive_bonus(scored, conceded)
    return gain if obtained else -loss


def check_score(score: int, tries: int) -> None:
    """Refuse un score négatif ou un nombre d'essais impossible."""
    if score < 0 or tries < 0:
        raise ValueError("Le score et les essais ne peuvent pas être négatifs.")
    if tries * POINTS_PER_TRY > score:
        raise ValueError(f"{tries} essais sont impossibles avec un score de {score}.")


@dataclass(frozen=True)
class MatchScore:
    home_score: int
    away_score: int
    home_tries: int
    away_tries: int

    def __post_init__(self):
        check_score(self.home_score, self.home_tries)
        check_score(self.away_score, self.away_tries)

    @property
    def gap(self) -> int:
        return self.home_score - self.away_score

    @property
    def outcome(self) -> Outcome:
        if self.gap > 0:
            return Outcome.HOME
        if self.gap < 0:
            return Outcome.AWAY
        return Outcome.DRAW


def odds(total_bets: int, bets_on_outcome: int) -> Decimal:
    """cote = max(1, (N + 1 - n) / N × 7), arrondie à 2 décimales."""
    if total_bets <= 0:
        raise ValueError("Pas de cote sans pari.")
    if not 0 <= bets_on_outcome <= total_bets:
        raise ValueError("Nombre de paris incohérent.")
    raw = Decimal((total_bets + 1 - bets_on_outcome) * 7) / Decimal(total_bets)
    return max(Decimal(1), raw).quantize(CENT, rounding=ROUND_HALF_UP)


def match_odds(predictions: Iterable[MatchScore]) -> dict[Outcome, Decimal]:
    """Cote de chaque issue. Vide s'il n'y a aucun pari."""
    outcomes = [prediction.outcome for prediction in predictions]
    if not outcomes:
        return {}
    return {o: odds(len(outcomes), outcomes.count(o)) for o in Outcome}


@dataclass(frozen=True)
class Surprise:
    gain: int
    loss: int
    happened: bool


@dataclass(frozen=True)
class Scored:
    points: Decimal
    outcome_correct: bool
    gap_exact: bool


def score_bet(
    prediction: MatchScore,
    result: MatchScore,
    outcome_odds: Decimal,
    surprise: Surprise | None = None,
    surprise_accepted: bool = False,
    home_bonus: Bonus = Bonus.NONE,
    away_bonus: Bonus = Bonus.NONE,
) -> Scored:
    """Points d'un pari. `outcome_odds` est la cote de l'issue réelle."""
    points = Decimal(0)
    outcome_correct = prediction.outcome == result.outcome
    gap_exact = outcome_correct and prediction.gap == result.gap

    if outcome_correct:
        points += 2 * outcome_odds
        if gap_exact:
            points += 4
        elif abs(prediction.gap - result.gap) <= CLOSE_GAP:
            points += 2

    points += 2 * (prediction.home_score == result.home_score)
    points += 2 * (prediction.away_score == result.away_score)
    points += prediction.home_tries == result.home_tries
    points += prediction.away_tries == result.away_tries

    home, away = result.home_score, result.away_score
    points += bonus_points(home_bonus, home, away, result.home_tries)
    points += bonus_points(away_bonus, away, home, result.away_tries)

    if surprise is not None and surprise_accepted:
        points += surprise.gain if surprise.happened else -surprise.loss

    return Scored(points.quantize(CENT), outcome_correct, gap_exact)
