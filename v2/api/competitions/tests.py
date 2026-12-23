from collections import Counter
from datetime import UTC, datetime
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import Competition, Match, Nation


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
