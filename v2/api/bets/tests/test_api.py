from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from circles.services import create_circle
from competitions.models import Competition, Match, Nation

from ..models import MatchBet
from ..services import settle_match

BET = {"home_score": 24, "away_score": 17, "home_tries": 3, "away_tries": 2}


class BetApiTests(TestCase):
    def setUp(self):
        self.competition = Competition.objects.create(name="6 nations", year=2027)
        self.a, self.b = (Nation.objects.create(name=name) for name in "AB")
        self.match = Match.objects.create(
            competition=self.competition,
            stage="Journée 1",
            kickoff=timezone.now() + timedelta(hours=1),
            home=self.a,
            away=self.b,
        )
        self.lea, self.tom = (
            User.objects.create_user(name, f"{name}@example.com", email_verified=True)
            for name in ("lea", "tom")
        )
        self.base = f"/api/competitions/{self.competition.pk}/"
        self.match_url = f"/api/matches/{self.match.pk}/"

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def bet(self, user, /, **data):
        return self.as_user(user).put(
            self.match_url + "bet/", {**BET, **data}, format="json"
        )

    def rank(self, user, nations, **data):
        return self.as_user(user).put(
            self.base + "ranking-bet/",
            {"nations": [nation.pk for nation in nations], **data},
            format="json",
        )

    def kick_off(self):
        Match.objects.update(kickoff=timezone.now() - timedelta(minutes=1))

    def finish(self):
        Match.objects.update(status="finished", **BET)
        settle_match(self.match)

    def test_public_pages(self):
        for url in ("/api/competitions/", self.base, self.base + "matches/",
                    self.base + "standings/", self.match_url):
            with self.subTest(url=url):
                self.assertEqual(APIClient().get(url).status_code, 200)
        nations = APIClient().get(self.base).data["nations"]
        self.assertEqual([nation["name"] for nation in nations], ["A", "B"])

    def test_private_pages(self):
        for url in ("leaderboard/", "ranking-bet/", "ranking-bets/"):
            with self.subTest(url=url):
                self.assertEqual(APIClient().get(self.base + url).status_code, 403)
        self.assertEqual(APIClient().get(self.match_url + "bets/").status_code, 403)
        self.assertEqual(APIClient().put(self.match_url + "bet/", BET).status_code, 403)

    def test_bet_then_modify(self):
        self.assertEqual(self.bet(self.lea).status_code, 200)
        self.assertEqual(self.bet(self.lea, home_score=30).status_code, 200)
        self.assertEqual(MatchBet.objects.count(), 1)
        data = self.as_user(self.lea).get(self.match_url).data
        self.assertEqual(data["my_bet"]["home_score"], 30)
        self.assertIsNone(self.as_user(self.tom).get(self.match_url).data["my_bet"])

    def test_invalid_bets(self):
        cases = [
            {"home_tries": 5},
            {"home_score": -1},
            {"home_score": 99999},
            {"home_score": None},
            {"surprise_accepted": True},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.assertEqual(self.bet(self.lea, **data).status_code, 400)

    def test_points_cannot_be_sent(self):
        self.bet(self.lea, points=100, user=self.tom.pk)
        bet = MatchBet.objects.get()
        self.assertEqual((bet.user, bet.points), (self.lea, None))

    def test_email_must_be_verified(self):
        self.lea.email_verified = False
        self.assertEqual(self.bet(self.lea).status_code, 403)
        self.assertEqual(self.rank(self.lea, [self.a, self.b]).status_code, 403)

    def test_closed_after_kickoff(self):
        self.kick_off()
        self.assertEqual(self.bet(self.lea).status_code, 409)
        self.assertEqual(self.rank(self.lea, [self.a, self.b]).status_code, 409)
        self.assertFalse(APIClient().get(self.match_url).data["is_open"])

    def test_odds_and_other_bets_hidden_until_kickoff(self):
        self.bet(self.lea)
        client = self.as_user(self.tom)
        self.assertIsNone(client.get(self.match_url).data["odds"])
        self.assertEqual(client.get(self.match_url + "bets/").status_code, 403)

        self.kick_off()
        live = client.get(self.match_url).data["odds"]
        self.assertEqual(live["home"], 7.0)
        (row,) = client.get(self.match_url + "bets/").data["results"]
        self.assertEqual((row["username"], row["home_score"]), ("lea", 24))

        self.finish()
        self.assertEqual(client.get(self.match_url).data["odds"], live)

    def test_no_bet_no_odds(self):
        self.kick_off()
        self.assertIsNone(APIClient().get(self.match_url).data["odds"])

    def test_ranking_bet(self):
        client = self.as_user(self.lea)
        self.assertEqual(client.get(self.base + "ranking-bet/").status_code, 404)
        response = self.rank(self.lea, [self.b, self.a], grand_slam=True)
        self.assertEqual(response.status_code, 200)
        data = client.get(self.base + "ranking-bet/").data
        self.assertEqual(data["nations"], [self.b.pk, self.a.pk])
        self.assertTrue(data["grand_slam"])

        self.assertEqual(client.get(self.base + "ranking-bets/").status_code, 403)
        self.kick_off()
        data = self.as_user(self.tom).get(self.base + "ranking-bets/").data
        self.assertEqual(data["count"], 1)

    def test_invalid_ranking_bets(self):
        client = self.as_user(self.lea)
        for ids in ([], [self.a.pk], [self.a.pk] * 2, [self.a.pk, 9999], ["x"]):
            with self.subTest(ids=ids):
                response = client.put(
                    self.base + "ranking-bet/", {"nations": ids}, format="json"
                )
                self.assertEqual(response.status_code, 400)

    def test_leaderboard_and_standings(self):
        self.bet(self.lea)
        self.bet(self.tom, home_score=10, home_tries=1)
        self.kick_off()
        self.finish()
        client = self.as_user(self.tom)
        data = client.get(self.base + "leaderboard/").data
        self.assertEqual([row["username"] for row in data["results"]], ["lea", "tom"])
        self.assertEqual(data["me"]["rank"], 2)
        table = client.get(self.base + "standings/").data
        self.assertEqual([(row["nation"]["name"], row["points"]) for row in table],
                         [("A", 4), ("B", 1)])

    def test_circle_filter(self):
        circle = create_circle(self.lea, "Seule")
        self.bet(self.lea)
        self.bet(self.tom)
        self.kick_off()
        lea = self.as_user(self.lea)
        for url in (self.base + "leaderboard/", self.match_url + "bets/"):
            with self.subTest(url=url):
                data = lea.get(url, {"circle": circle.pk}).data
                self.assertEqual([r["username"] for r in data["results"]], ["lea"])
                outsider = self.as_user(self.tom).get(url, {"circle": circle.pk})
                self.assertEqual(outsider.status_code, 404)
                self.assertEqual(lea.get(url, {"circle": "x"}).status_code, 400)

    def test_match_list_query_count_is_constant(self):
        for _ in range(5):
            self.match.pk = None
            self.match.save(force_insert=True)
        with self.assertNumQueries(3):  # compétition, matchs, mes paris
            self.as_user(self.lea).get(self.base + "matches/")
