"""Cas de test repris de .claude/skills/regles-de-calcul/SKILL.md."""

from decimal import Decimal
from itertools import combinations
from unittest import TestCase

from . import (
    Bonus,
    FixtureResult,
    MatchScore,
    Outcome,
    Surprise,
    match_odds,
    odds,
    ranking_points,
    score_bet,
    standings,
)


def score(home, away, home_tries, away_tries):
    return MatchScore(home, away, home_tries, away_tries)


class OddsTests(TestCase):
    def test_table(self):
        cases = [
            (10, 6, "3.50"),
            (10, 3, "5.60"),
            (10, 1, "7.00"),
            (10, 10, "1.00"),
            (100, 80, "1.47"),
            (100, 15, "6.02"),
            (1, 1, "7.00"),
        ]
        for total, on_outcome, expected in cases:
            with self.subTest(total=total, on_outcome=on_outcome):
                self.assertEqual(odds(total, on_outcome), Decimal(expected))

    def test_no_bet_has_no_odds(self):
        self.assertEqual(match_odds([]), {})
        with self.assertRaises(ValueError):
            odds(0, 0)

    def test_odds_per_outcome(self):
        bets = [score(20, 10, 2, 1)] * 6 + [score(10, 20, 1, 2)] * 3 + [score(10, 10, 1, 1)]
        result = match_odds(bets)
        self.assertEqual(result[Outcome.HOME], Decimal("3.50"))
        self.assertEqual(result[Outcome.AWAY], Decimal("5.60"))
        self.assertEqual(result[Outcome.DRAW], Decimal("7.00"))


class ScoreValidationTests(TestCase):
    def test_impossible_tries(self):
        with self.assertRaises(ValueError):
            score(14, 10, 3, 1)

    def test_negative_value(self):
        with self.assertRaises(ValueError):
            score(-1, 10, 0, 1)

    def test_exactly_five_points_per_try(self):
        score(15, 0, 3, 0)


class MatchPointsTests(TestCase):
    result = score(24, 17, 3, 2)
    odds = Decimal("3.50")

    def test_table(self):
        cases = [
            ((24, 17, 3, 2), 17),
            ((27, 17, 3, 2), 13),
            ((30, 18, 4, 2), 10),
            ((31, 18, 4, 2), 8),
            ((40, 10, 5, 1), 7),
            ((10, 17, 1, 2), 3),
            ((17, 24, 2, 3), 0),
        ]
        for prediction, expected in cases:
            with self.subTest(prediction=prediction):
                scored = score_bet(score(*prediction), self.result, self.odds)
                self.assertEqual(scored.points, expected)

    def test_draw(self):
        scored = score_bet(score(13, 13, 1, 1), score(20, 20, 2, 2), Decimal("7.00"))
        self.assertEqual(scored.points, 18)
        self.assertTrue(scored.gap_exact)

    def test_bonuses(self):
        none, off, defensive = Bonus.NONE, Bonus.OFFENSIVE, Bonus.DEFENSIVE
        cases = [
            # Résultat, bonus domicile, bonus extérieur, points. Aucun autre point marqué.
            ((24, 27, 4, 3), off, defensive, 2 - 1),  # Exemple de l'étude
            ((27, 24, 3, 4), off, defensive, -2 + 4),
            ((40, 36, 5, 5), off, defensive, 2 + 4),  # Maximum
            ((40, 36, 5, 5), none, off, 2),  # Le perdant peut avoir l'offensif
            ((20, 13, 3, 1), off, off, -4),  # Minimum ; 3 essais ne suffisent pas
            ((20, 13, 3, 1), none, defensive, 4),  # Défaite de 7
            ((21, 13, 3, 1), none, defensive, -1),  # Défaite de 8
            ((20, 13, 3, 1), defensive, none, -1),  # Le vainqueur n'a pas de défensif
            ((20, 20, 2, 2), defensive, defensive, -2),  # Un nul non plus
            ((40, 36, 5, 5), none, none, 0),
        ]
        for result, home, away, expected in cases:
            with self.subTest(result=result, home=home, away=away):
                actual = score(*result)
                # Mauvaise issue, scores et essais faux : seuls les bonus comptent.
                wrong = score(100, 101, 0, 0) if actual.gap >= 0 else score(101, 100, 0, 0)
                scored = score_bet(wrong, actual, self.odds, None, False, home, away)
                self.assertEqual(scored.points, expected)

    def test_surprise(self):
        exact = self.result
        happened = Surprise(gain=3, loss=2, happened=True)
        missed = Surprise(gain=3, loss=2, happened=False)
        cases = [(happened, True, 20), (missed, True, 15), (missed, False, 17)]
        for surprise, accepted, expected in cases:
            with self.subTest(surprise=surprise, accepted=accepted):
                scored = score_bet(exact, self.result, self.odds, surprise, accepted)
                self.assertEqual(scored.points, expected)

    def test_details(self):
        surprise = Surprise(gain=3, loss=2, happened=False)
        scored = score_bet(
            score(27, 17, 3, 2), self.result, self.odds, surprise, True, Bonus.OFFENSIVE
        )
        self.assertEqual(
            scored.details,
            {
                "outcome": 7,
                "gap_close": 2,
                "away_score": 2,
                "home_tries": 1,
                "away_tries": 1,
                "home_bonus": -2,
                "surprise": -2,
            },
        )
        self.assertEqual(scored.points, 9)
        exact = score_bet(self.result, self.result, self.odds).details
        self.assertEqual((exact["gap_exact"], "gap_close" in exact), (4, False))

    def test_total_can_be_negative(self):
        missed = Surprise(gain=3, loss=2, happened=False)
        scored = score_bet(score(17, 24, 2, 3), self.result, self.odds, missed, True)
        self.assertEqual(scored.points, -2)


NATIONS = ["A", "B", "C", "D", "E", "F"]


def round_robin(winner_score=(20, 10, 2, 1)):
    """Chaque nation bat toutes celles qui la suivent dans NATIONS."""
    return [
        FixtureResult(home, away, score(*winner_score)) for home, away in combinations(NATIONS, 2)
    ]


class StandingsTests(TestCase):
    def test_points_and_bonuses(self):
        table = standings([FixtureResult("A", "B", score(27, 20, 4, 2))])
        self.assertEqual([(s.nation, s.points) for s in table], [("A", 5), ("B", 1)])

    def test_no_losing_bonus_beyond_seven(self):
        table = standings([FixtureResult("A", "B", score(28, 20, 3, 2))])
        self.assertEqual(table[1].points, 0)

    def test_grand_slam(self):
        table = standings(round_robin())
        self.assertEqual([s.nation for s in table], NATIONS)
        self.assertTrue(table[0].grand_slam)
        self.assertEqual(table[0].points, 5 * 4 + 3)
        self.assertTrue(table[-1].lost_every_match)


class RankingPointsTests(TestCase):
    final = standings(round_robin())

    def test_perfect_without_options(self):
        self.assertEqual(ranking_points(NATIONS, self.final), 29)

    def test_maximum(self):
        self.assertEqual(ranking_points(NATIONS, self.final, True, True), 35)

    def test_options_follow_the_predicted_team(self):
        swapped = ["B", "A", "C", "D", "F", "E"]
        self.assertEqual(ranking_points(swapped, self.final), 4)
        self.assertEqual(ranking_points(swapped, self.final, True, True), -2)

    def test_each_nation_once(self):
        with self.assertRaises(ValueError):
            ranking_points(["A", "A", "C", "D", "E", "F"], self.final)
