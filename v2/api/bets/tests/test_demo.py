from datetime import UTC, datetime
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TestCase

from accounts.models import User
from bets.models import MatchBet, RankingBet
from bets.services import leaderboard
from circles.models import Circle
from competitions.models import Competition, Match
from scoring import Outcome, match_odds

DURING = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
BEFORE_FINAL = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
AFTER = datetime(2027, 1, 20, 12, 0, tzinfo=UTC)


class DemoTests(TestCase):
    def run_command(self, now=DURING, **options):
        with patch("django.utils.timezone.now", return_value=now):
            call_command("create_demo", stdout=StringIO(), **options)

    def test_running_competition_then_final_results(self):
        self.run_command()
        self.run_command()
        competition = Competition.objects.get()
        self.assertEqual(competition.state, Competition.State.ACTIVE)
        self.assertEqual(competition.matches.count(), 16)
        self.assertEqual(competition.matches.filter(status=Match.Status.FINISHED).count(), 6)
        self.assertEqual(len(leaderboard(competition)), 37)
        self.assertFalse(RankingBet.objects.filter(points__isnull=False).exists())
        bets = MatchBet.objects.count()

        self.run_command(AFTER)
        self.assertEqual(MatchBet.objects.count(), bets)
        self.assertFalse(competition.matches.exclude(status=Match.Status.FINISHED).exists())
        self.assertFalse(MatchBet.objects.filter(points__isnull=True).exists())
        self.assertFalse(RankingBet.objects.filter(points__isnull=True).exists())
        for item in [*Match.objects.all(), *MatchBet.objects.all()]:
            item.full_clean()

    def test_player_joins_and_keeps_upcoming_matches_open(self):
        player = User.objects.create_user("Moi", "moi@example.com", "x", email_verified=True)
        self.run_command(player=["moi"])
        self.assertTrue(player.match_bets.exists())
        self.assertFalse(player.match_bets.filter(match__status="scheduled").exists())
        self.assertTrue(Circle.objects.get().members.filter(pk=player.pk).exists())

    def test_only_the_final_stays_open(self):
        player = User.objects.create_user("Moi", "moi@example.com", "x", email_verified=True)
        self.run_command(BEFORE_FINAL, player=["Moi"])
        final = Match.objects.get(status=Match.Status.SCHEDULED)
        self.assertEqual(final.stage, "Finale")
        self.assertTrue(final.is_open(BEFORE_FINAL))
        self.assertTrue(final.bets.exists())
        self.assertEqual(player.match_bets.count(), 15)

    def test_late_players_get_bets_on_finished_matches(self):
        self.run_command(AFTER)
        players = [
            User.objects.create_user(name, f"{name}@example.com", "x", email_verified=True)
            for name in ("Moi", "Toi")
        ]
        Match.objects.filter(stage="Journée 5").update(kickoff=datetime(2027, 1, 16, tzinfo=UTC))
        self.run_command(AFTER, player=["Moi", "Toi"])
        for player in players:
            self.assertEqual(player.match_bets.filter(points__isnull=False).count(), 16)
            self.assertIsNotNone(player.ranking_bets.get().points)
        self.assertEqual(
            Match.objects.filter(stage="Journée 5").last().kickoff,
            datetime(2026, 12, 26, 20, 10, tzinfo=UTC),
        )
        for match in Match.objects.all():
            odds = match_odds(bet.prediction for bet in match.bets.all())
            self.assertEqual(match.odds_home, odds[Outcome.HOME])

    def test_unknown_player(self):
        with self.assertRaises(CommandError):
            self.run_command(player=["personne"])
        self.assertFalse(Competition.objects.exists())

    def test_delete_only_removes_the_demo(self):
        User.objects.create_user("Moi", "moi@example.com", "x")
        call_command("create_six_nations_2027", stdout=StringIO())
        self.run_command(player=["Moi"])
        self.run_command(delete=True)
        self.assertEqual(User.objects.get().username, "Moi")
        self.assertEqual(Competition.objects.get().year, 2027)
        self.assertFalse(Circle.objects.exists())
