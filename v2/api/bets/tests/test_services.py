from datetime import UTC, datetime, timedelta
from itertools import combinations

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from circles.models import Circle, Membership
from competitions.models import Competition, Match, Nation
from scoring import MatchScore

from ..models import MatchBet
from ..services import (
    BetClosed,
    BetError,
    leaderboard,
    leaderboard_with_changes,
    save_match_bet,
    save_ranking_bet,
    settle_match,
    settle_rankings,
)

KICKOFF = datetime(2027, 2, 5, 20, 10, tzinfo=UTC)
BEFORE = KICKOFF - timedelta(seconds=1)
RESULT = MatchScore(24, 17, 3, 2)
WRONG = MatchScore(17, 24, 2, 3)


class BaseTestCase(TestCase):
    def setUp(self):
        self.competition = Competition.objects.create(name="6 nations", year=2027)
        self.nations = [Nation.objects.create(name=name) for name in "ABCDEF"]
        self.match = self.add_match(self.nations[0], self.nations[1])
        self.users = [
            User.objects.create_user(f"joueur{i}", f"joueur{i}@example.com", email_verified=True)
            for i in range(3)
        ]

    def add_match(self, home, away, **kwargs):
        return Match.objects.create(
            competition=self.competition,
            stage="Journée 1",
            kickoff=KICKOFF,
            home=home,
            away=away,
            **kwargs,
        )

    def finish(self, match, result=RESULT, **kwargs):
        values = {
            "status": Match.Status.FINISHED,
            "home_score": result.home_score,
            "away_score": result.away_score,
            "home_tries": result.home_tries,
            "away_tries": result.away_tries,
            **kwargs,
        }
        Match.objects.filter(pk=match.pk).update(**values)
        settle_match(match)
        match.refresh_from_db()

    def points(self, user):
        return MatchBet.objects.get(user=user, match=self.match).points


class SaveMatchBetTests(BaseTestCase):
    def test_second_bet_replaces_the_first(self):
        save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)
        save_match_bet(self.users[0], self.match, WRONG, now=BEFORE)
        self.assertEqual(MatchBet.objects.get().prediction, WRONG)

    def test_email_must_be_verified(self):
        self.users[0].email_verified = False
        with self.assertRaises(BetError):
            save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)
        with self.assertRaises(BetError):
            save_ranking_bet(self.users[0], self.competition, self.nations[:2], now=BEFORE)

    def test_closed_at_exact_kickoff(self):
        with self.assertRaises(BetClosed):
            save_match_bet(self.users[0], self.match, RESULT, now=KICKOFF)

    def test_closed_when_cancelled(self):
        Match.objects.update(status=Match.Status.CANCELLED)
        with self.assertRaises(BetClosed):
            save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)

    def test_surprise_must_exist(self):
        with self.assertRaises(BetError):
            save_match_bet(self.users[0], self.match, RESULT, True, now=BEFORE)

    def test_database_refuses_duplicates(self):
        bet = save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)
        bet.pk = None
        with self.assertRaises(IntegrityError), transaction.atomic():
            bet.save(force_insert=True)


class SettleMatchTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        for user, prediction in zip(self.users, [RESULT, RESULT, WRONG], strict=True):
            save_match_bet(user, self.match, prediction, now=BEFORE)

    def test_points(self):
        # Cote : (3 + 1 - 2) / 3 × 7 = 4,67
        self.finish(self.match)
        self.assertEqual(float(self.match.odds_home), 4.67)
        self.assertEqual(float(self.points(self.users[0])), 2 * 4.67 + 10)
        self.assertEqual(self.points(self.users[2]), 0)

    def test_settling_twice_changes_nothing(self):
        self.finish(self.match)
        before = list(MatchBet.objects.order_by("pk").values())
        settle_match(self.match)
        self.assertEqual(list(MatchBet.objects.order_by("pk").values()), before)

    def test_correction(self):
        self.finish(self.match)
        self.finish(self.match, WRONG)
        self.assertEqual(self.points(self.users[0]), 0)
        # Cote : (3 + 1 - 1) / 3 × 7 = 7
        self.assertEqual(self.points(self.users[2]), 24)

    def test_deleted_account_does_not_change_odds(self):
        self.finish(self.match)
        before = self.points(self.users[0])
        self.users[2].delete()
        settle_match(self.match)
        self.assertEqual(self.points(self.users[0]), before)

    def test_cancelled_match_gives_nothing(self):
        self.finish(self.match)
        Match.objects.update(status=Match.Status.CANCELLED)
        settle_match(self.match)
        self.match.refresh_from_db()
        self.assertIsNone(self.points(self.users[0]))
        self.assertIsNone(self.match.odds_home)

    def test_match_without_bets(self):
        other = self.add_match(self.nations[2], self.nations[3])
        self.finish(other)
        self.assertIsNone(other.odds_home)


class SurpriseTests(BaseTestCase):
    def test_accepted_or_passed(self):
        Match.objects.update(surprise_text="Un drop", surprise_gain=3, surprise_loss=2)
        save_match_bet(self.users[0], self.match, WRONG, True, now=BEFORE)
        save_match_bet(self.users[1], self.match, WRONG, False, now=BEFORE)
        self.finish(self.match, surprise_happened=False)
        self.assertEqual(self.points(self.users[0]), -2)
        self.assertEqual(self.points(self.users[1]), 0)
        self.finish(self.match, surprise_happened=True)
        self.assertEqual(self.points(self.users[0]), 3)

    def test_finished_match_requires_surprise_result(self):
        Match.objects.update(surprise_text="Un drop")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.finish(self.match)


class RankingTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.matches = [self.match] + [
            self.add_match(home, away) for home, away in list(combinations(self.nations, 2))[1:]
        ]

    def bet(self, nations=None, **kwargs):
        kwargs.setdefault("now", BEFORE)
        return save_ranking_bet(self.users[0], self.competition, nations or self.nations, **kwargs)

    def test_points_only_when_every_match_is_played(self):
        bet = self.bet(grand_slam=True, lost_every_match=True)
        for match in self.matches[:-1]:
            self.finish(match)
        settle_rankings(self.competition)
        bet.refresh_from_db()
        self.assertIsNone(bet.points)

        self.finish(self.matches[-1])
        settle_rankings(self.competition)
        bet.refresh_from_db()
        self.assertEqual(bet.points, 35)

    def test_can_be_modified_before_the_deadline(self):
        self.bet()
        bet = self.bet(self.nations[::-1])
        self.assertEqual([line.nation for line in bet.lines.all()], self.nations[::-1])

    def test_closed_at_first_kickoff(self):
        with self.assertRaises(BetClosed):
            self.bet(now=KICKOFF)

    def test_every_nation_once(self):
        with self.assertRaises(BetError):
            self.bet(self.nations[:5])


class LeaderboardTests(BaseTestCase):
    def test_general_and_circle(self):
        for user, prediction in zip(self.users, [WRONG, RESULT, RESULT], strict=True):
            save_match_bet(user, self.match, prediction, now=BEFORE)
        self.finish(self.match)
        rows = leaderboard(self.competition)
        self.assertEqual(
            [(row.rank, row.user.username) for row in rows],
            [(1, "joueur1"), (1, "joueur2"), (3, "joueur0")],
        )

        newcomer = User.objects.create_user("nouveau", "nouveau@example.com")
        circle = Circle.objects.create(name="Amis", owner=self.users[0])
        for user in (self.users[0], self.users[1], newcomer):
            Membership.objects.create(user=user, circle=circle)
        rows = leaderboard(self.competition, circle)
        self.assertEqual(
            [(row.rank, row.user.username) for row in rows],
            [(1, "joueur1"), (2, "joueur0"), (2, "nouveau")],
        )

    def ranks(self, circle=None):
        rows = leaderboard_with_changes(self.competition, circle)
        return {row.user.username: (row.previous_rank, row.rank) for row in rows}

    def test_rank_changes(self):
        a, b, c = self.users
        save_match_bet(a, self.match, RESULT, now=BEFORE)
        save_match_bet(b, self.match, WRONG, now=BEFORE)
        second = self.add_match(self.nations[2], self.nations[3])
        Match.objects.filter(pk=second.pk).update(kickoff=KICKOFF + timedelta(days=1))
        save_match_bet(a, second, WRONG, now=BEFORE)
        save_match_bet(b, second, RESULT, now=BEFORE)
        save_match_bet(c, second, RESULT, now=BEFORE)

        self.finish(self.match)
        # Un seul match joué : rien à comparer.
        self.assertEqual(self.ranks(), {"joueur0": (None, 1), "joueur1": (None, 2)})

        # Issue seule à 2 × 4,67 pour b et c, contre 2 × 7 au premier match pour a.
        self.finish(second)
        self.assertEqual(self.ranks(), {"joueur0": (1, 1), "joueur1": (2, 2), "joueur2": (None, 2)})

        # Le résultat corrigé recalcule aussi l'évolution.
        self.finish(self.match, WRONG)
        self.assertEqual(self.ranks()["joueur0"], (2, 3))

        circle = Circle.objects.create(name="Duo", owner=a)
        for user in (a, b):
            Membership.objects.create(user=user, circle=circle)
        self.assertEqual(self.ranks(circle), {"joueur0": (2, 2), "joueur1": (1, 1)})

    def test_rank_before_the_last_match_ignores_the_ranking_bets(self):
        a, b, _ = self.users
        second = self.add_match(self.nations[0], self.nations[1])
        Match.objects.filter(pk=second.pk).update(kickoff=KICKOFF + timedelta(days=1))
        save_match_bet(a, self.match, MatchScore(30, 0, 3, 0), now=BEFORE)
        save_match_bet(b, self.match, RESULT, now=BEFORE)
        save_ranking_bet(a, self.competition, self.nations[:2], now=BEFORE)
        self.finish(self.match)
        self.finish(second)
        settle_rankings(self.competition)
        self.assertEqual(self.ranks(), {"joueur0": (2, 1), "joueur1": (1, 2)})

    def test_other_competitions_are_ignored(self):
        save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)
        self.finish(self.match)
        other = Competition.objects.create(name="Coupe du monde", year=2027)
        self.assertEqual(leaderboard(other), [])


class MatchValidationTests(BaseTestCase):
    def test_impossible_tries(self):
        self.match.home_score, self.match.home_tries = 10, 3
        with self.assertRaises(ValidationError):
            self.match.full_clean()

    def test_finished_without_result(self):
        self.match.status = Match.Status.FINISHED
        with self.assertRaises(ValidationError):
            self.match.full_clean()


class AdminTests(BaseTestCase):
    def test_entering_a_result_settles_the_bets(self):
        save_match_bet(self.users[0], self.match, RESULT, now=BEFORE)
        admin = User.objects.create_superuser("admin", "admin@example.com", "x")
        self.client.force_login(admin)
        response = self.client.post(
            reverse("admin:competitions_match_change", args=[self.match.pk]),
            {
                "competition": self.competition.pk,
                "stage": "Journée 1",
                "kickoff_0": "05/02/2027",
                "kickoff_1": "21:10",  # Heure de Paris
                "home": self.match.home_id,
                "away": self.match.away_id,
                "status": "finished",
                "home_score": 24,
                "away_score": 17,
                "home_tries": 3,
                "away_tries": 2,
                "surprise_gain": 0,
                "surprise_loss": 0,
                "surprise_happened": "unknown",
            },
        )
        self.assertEqual(response.status_code, 302)
        # Cote 7 pour un seul pari : 14 + 4 + 4 + 2
        self.assertEqual(self.points(self.users[0]), 24)
        self.match.refresh_from_db()
        self.assertEqual(self.match.kickoff, datetime(2027, 2, 5, 20, 10, tzinfo=UTC))

    def test_deleting_the_last_pending_match_settles_the_ranking(self):
        a, b, c = self.nations[:3]
        pending = self.add_match(b, a)
        bet = save_ranking_bet(self.users[0], self.competition, [a, b], now=BEFORE)
        self.finish(self.match)
        admin = User.objects.create_superuser("admin", "admin@example.com", "x")
        self.client.force_login(admin)
        self.client.post(
            reverse("admin:competitions_match_delete", args=[pending.pk]), {"post": "yes"}
        )
        bet.refresh_from_db()
        self.assertEqual(bet.points, 21)  # 2 places, vainqueur, classement parfait

        pending = self.add_match(b, c)
        settle_rankings(self.competition)
        bet.refresh_from_db()
        self.assertIsNone(bet.points)
        self.client.post(
            reverse("admin:competitions_match_changelist"),
            {"action": "delete_selected", "_selected_action": [pending.pk], "post": "yes"},
        )
        bet.refresh_from_db()
        self.assertEqual(bet.points, 21)

    def test_pages_load(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "x")
        self.client.force_login(admin)
        for name in ("accounts_user_add", "bets_matchbet_changelist", "circles_circle_add"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(f"admin:{name}")).status_code, 200)


class BetAdminTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.admin = User.objects.create_superuser("admin", "admin@example.com", "x")
        self.client.force_login(self.admin)
        self.bet = save_match_bet(
            self.users[0], self.match, MatchScore(43, 38, 6, 5), home_bonus="offensive", now=BEFORE
        )
        self.ranking = save_ranking_bet(
            self.users[0], self.competition, self.nations[:2], grand_slam=True, now=BEFORE
        )
        self.set_kickoff(timedelta(hours=1))

    def set_kickoff(self, delay):
        Match.objects.update(kickoff=timezone.now() + delay)

    def page(self, name, *args, query=""):
        return self.client.get(reverse(f"admin:bets_{name}", args=args) + query)

    def pages(self):
        return [
            self.page("matchbet_changelist"),
            self.page("matchbet_change", self.bet.pk),
            self.page("rankingbet_change", self.ranking.pk),
        ]

    def test_content_is_hidden_until_kickoff(self):
        for response in self.pages():
            self.assertContains(response, "joueur0")
            self.assertContains(response, "masqué")
            for secret in ("43 – 38", "6 – 5", "offensif", "passé", "1. A", "grand chelem"):
                self.assertNotContains(response, secret)

        self.set_kickoff(-timedelta(minutes=1))
        listing, match, ranking = self.pages()
        self.assertContains(listing, "43 – 38")
        self.assertContains(match, "6 – 5")
        self.assertContains(match, "offensif – aucun")
        self.assertContains(match, "passé")
        self.assertContains(ranking, "1. A, 2. B")
        self.assertContains(ranking, "grand chelem")

    def test_url_filters_do_not_leak(self):
        for query in ("?home_score=43", "?match__competition__matches__bets__home_score=43"):
            with self.assertLogs("django.security", "ERROR"):
                response = self.page("matchbet_changelist", query=query)
            self.assertEqual(response.status_code, 400)
        query = f"?match__competition__id__exact={self.competition.pk}"
        self.assertContains(self.page("matchbet_changelist", query=query), "joueur0")

    def test_bets_cannot_be_changed_or_deleted(self):
        self.set_kickoff(-timedelta(minutes=1))
        for name, pk in (("matchbet", self.bet.pk), ("rankingbet", self.ranking.pk)):
            for action in ("change", "delete"):
                url = reverse(f"admin:bets_{name}_{action}", args=[pk])
                self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
            self.client.post(
                reverse(f"admin:bets_{name}_changelist"),
                {"action": "delete_selected", "_selected_action": [pk], "post": "yes"},
            )
        self.assertEqual(MatchBet.objects.count(), 1)
        self.ranking.refresh_from_db()

    def test_deleting_a_player_removes_their_bets(self):
        url = reverse("admin:accounts_user_delete", args=[self.users[0].pk])
        self.client.post(url, {"post": "yes"})
        self.assertFalse(MatchBet.objects.exists())
