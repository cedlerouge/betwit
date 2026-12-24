from collections import Counter
from datetime import UTC, datetime, timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import Competition, Match, Nation
from .stats import match_stats


class SixNations2027Tests(TestCase):
    def run_command(self):
        output = StringIO()
        call_command("create_six_nations_2027", stdout=output)
        return output.getvalue()

    def test_complete_round_robin(self):
        self.run_command()
        matches = list(Match.objects.select_related("home", "away"))
        self.assertEqual(len(matches), 15)
        self.assertEqual(Nation.objects.count(), 6)
        self.assertEqual(len({frozenset((m.home_id, m.away_id)) for m in matches}), 15)

        days = {}
        for match in matches:
            days.setdefault(match.stage, []).extend((match.home_id, match.away_id))
        self.assertEqual(len(days), 5)
        for day, nations in days.items():
            with self.subTest(day=day):  # Chaque nation joue une fois par journée
                self.assertEqual(len(set(nations)), 6)

        home_matches = Counter(match.home.name for match in matches)
        self.assertEqual(sorted(home_matches.values()), [2, 2, 2, 3, 3, 3])

    def test_deadline_is_the_opening_match(self):
        self.run_command()
        self.assertEqual(
            Competition.objects.get().ranking_deadline,
            datetime(2027, 2, 5, 20, 10, tzinfo=UTC),
        )

    def test_running_again_keeps_the_organizer_changes(self):
        self.run_command()
        moved = datetime(2027, 2, 7, 15, 0, tzinfo=UTC)
        first = Match.objects.first()
        Match.objects.filter(pk=first.pk).update(kickoff=moved)
        self.assertIn("0 matchs créés, 15 déjà présents", self.run_command())
        first.refresh_from_db()
        self.assertEqual(first.kickoff, moved)


class HistoryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.output = StringIO()
        call_command("create_six_nations_2027", stdout=StringIO())
        call_command("import_six_nations_history", stdout=cls.output)
        call_command("import_six_nations_history", stdout=cls.output)

    def game(self, home, away, year=2027):
        return Match.objects.get(competition__year=year, home__name=home, away__name=away)

    def test_import_is_complete_valid_and_repeatable(self):
        self.assertIn("150 matchs importés, 0 déjà", self.output.getvalue())
        self.assertIn("0 matchs importés, 150 déjà", self.output.getvalue())
        for match in Match.objects.exclude(competition__year=2027):
            match.full_clean()
        for competition in Competition.objects.all():
            with self.subTest(year=competition.year):
                pairs = {frozenset((m.home_id, m.away_id)) for m in competition.matches.all()}
                self.assertEqual(len(pairs), 15)

    def test_stats(self):
        stats = self.client.get(f"/api/matches/{self.game('France', 'Galles').pk}/stats/").json()
        # 6 nations 2026 : 36-14, 54-12, 33-8, 40-50, 48-46
        self.assertEqual(stats["home"]["scored"], 42.2)
        self.assertEqual(stats["home"]["conceded"], 26.0)
        self.assertEqual(len(stats["away"]["matches"]), 5)
        meetings = stats["meetings"]
        self.assertEqual(meetings["since"], 2017)
        self.assertEqual(
            meetings["home_wins"] + meetings["draws"] + meetings["away_wins"],
            10,
        )
        self.assertEqual(
            [meetings["matches"][0][k] for k in ("home", "home_score", "away_score")],
            ["Galles", 12, 54],
        )

    def test_only_earlier_finished_matches_count(self):
        match = self.game("France", "Galles", 2017)
        stats = match_stats(match)
        self.assertEqual(stats["meetings"]["matches"], [])
        self.assertEqual(len(stats["home"]["matches"]), 4)
        opener = Match.objects.get(competition__year=2017, stage="Journée 1", home__name="Écosse")
        opener.kickoff -= timedelta(days=30)
        self.assertEqual(
            match_stats(opener)["home"],
            {"matches": [], "scored": None, "conceded": None, "tries": None},
        )
