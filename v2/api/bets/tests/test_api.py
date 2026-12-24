from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from circles.services import create_circle
from competitions.models import Competition, Match, Nation

from ..models import MatchBet
from ..services import settle_match

BET = {"home_score": 24, "away_score": 17, "home_tries": 3, "away_tries": 2}


class ApiTestCase(TestCase):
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
        return self.as_user(user).put(self.match_url + "bet/", {**BET, **data}, format="json")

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


class BetApiTests(ApiTestCase):
    def test_public_pages(self):
        for url in (
            "/api/competitions/",
            self.base,
            self.base + "matches/",
            self.base + "standings/",
            self.match_url,
        ):
            with self.subTest(url=url):
                self.assertEqual(APIClient().get(url).status_code, 200)
        nations = APIClient().get(self.base).data["nations"]
        self.assertEqual([nation["name"] for nation in nations], ["A", "B"])

    def test_private_pages(self):
        for url in ("leaderboard/", "progress/", "ranking-bet/", "ranking-bets/"):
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
            {"home_bonus": "autre"},
            {"away_bonus": None},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.assertEqual(self.bet(self.lea, **data).status_code, 400)

    def test_bonuses(self):
        # Mauvais vainqueur, mais A défensif (défaite de 4) : on se rattrape.
        data = self.bet(self.lea, home_bonus="defensive", away_bonus="offensive").data
        self.assertEqual((data["home_bonus"], data["away_bonus"]), ("defensive", "offensive"))
        self.kick_off()
        (row,) = self.as_user(self.tom).get(self.match_url + "bets/").data["results"]
        self.assertEqual(row["home_bonus"], "defensive")
        Match.objects.update(
            status="finished", home_score=16, away_score=20, home_tries=1, away_tries=4
        )
        settle_match(self.match)
        self.assertEqual(MatchBet.objects.get().points, 4 + 2)

    def test_bonuses_are_optional(self):
        self.bet(self.lea, home_bonus="offensive")
        data = self.bet(self.lea).data
        self.assertEqual((data["home_bonus"], data["away_bonus"]), ("", ""))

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

    def test_details_of_my_points(self):
        self.bet(self.lea, home_bonus="offensive")
        client = self.as_user(self.lea)
        self.assertIsNone(client.get(self.match_url).data["my_bet"]["details"])
        self.kick_off()
        self.finish()
        for bet in (
            client.get(self.match_url).data["my_bet"],
            client.get(self.base + "matches/").data[0]["my_bet"],
        ):
            self.assertEqual(bet["details"]["outcome"], 14)
            self.assertEqual(bet["details"]["home_bonus"], -2)
            self.assertEqual(sum(bet["details"].values()), bet["points"])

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
                response = client.put(self.base + "ranking-bet/", {"nations": ids}, format="json")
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
        self.assertEqual(
            [(row["nation"]["name"], row["points"]) for row in table], [("A", 4), ("B", 1)]
        )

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

    def test_progress(self):
        zoe = User.objects.create_user("zoe", "zoe@example.com", email_verified=True)
        circle = create_circle(self.lea, "Duo")
        circle.memberships.create(user=zoe)
        self.bet(self.lea)
        self.bet(self.tom, home_score=10, home_tries=1)
        # Match à venir : aucun pari ni point ne doit apparaître.
        self.match.pk = None
        self.match.kickoff += timedelta(days=7)
        self.match.save(force_insert=True)
        self.as_user(self.lea).put(f"/api/matches/{self.match.pk}/bet/", BET, format="json")
        self.match = Match.objects.order_by("pk").first()
        Match.objects.filter(pk=self.match.pk).update(status="finished", **BET)
        settle_match(self.match)

        url = self.base + "progress/"
        board = self.as_user(self.lea).get(self.base + "leaderboard/").data["results"]
        data = self.as_user(self.lea).get(url).data
        self.assertEqual([m["id"] for m in data["matches"]], [self.match.pk])
        self.assertEqual(
            [(p["username"], p["points"]) for p in data["players"]],
            [(row["username"], [row["points"]]) for row in board],
        )
        total = sum(row["points"] for row in board)
        self.assertAlmostEqual(data["matches"][0]["average"], total / 2)

        # Dans l'équipe : la moyenne ignore les autres, et sans pari il n'y a pas de points.
        data = self.as_user(self.lea).get(url, {"circle": circle.pk}).data
        lea, other = data["players"]
        self.assertEqual((other["username"], other["points"]), ("zoe", [None]))
        self.assertEqual(data["matches"][0]["average"], lea["points"][0])
        self.assertEqual(self.as_user(self.tom).get(url, {"circle": circle.pk}).status_code, 404)

    def test_progress_always_includes_me(self):
        self.bet(self.tom, home_score=10, home_tries=1)
        self.bet(self.lea)
        self.kick_off()
        self.finish()
        with patch("bets.services.PROGRESS_PLAYERS", 0):
            data = self.as_user(self.tom).get(self.base + "progress/").data
        self.assertEqual([player["username"] for player in data["players"]], ["tom"])

    def test_match_list_query_count_is_constant(self):
        for _ in range(5):
            self.match.pk = None
            self.match.save(force_insert=True)
        with self.assertNumQueries(3):  # compétition, matchs, mes paris
            self.as_user(self.lea).get(self.base + "matches/")


class ResultApiTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user("orga", "orga@example.com", is_staff=True)
        self.staff.user_permissions.add(Permission.objects.get(codename="change_match"))

    def enter(self, user, **data):
        return self.as_user(user).put(self.match_url + "result/", {**BET, **data}, format="json")

    def points(self):
        return MatchBet.objects.get().points

    def test_enter_then_correct(self):
        self.bet(self.lea)
        self.kick_off()
        self.assertEqual(self.enter(self.staff).status_code, 204)
        self.assertEqual(self.points(), 24)
        # Victoire de l'autre équipe : seul le nombre d'essais reste juste.
        self.enter(self.staff, home_score=16, away_score=20)
        self.assertEqual(self.points(), 2)

    def test_reserved_to_organisers(self):
        self.kick_off()
        assistant = User.objects.create_user("aide", "aide@example.com", is_staff=True)
        for user in (self.lea, assistant):
            self.assertEqual(self.enter(user).status_code, 403)
            self.assertFalse(self.as_user(user).get("/api/me/").data["can_enter_results"])
        self.assertTrue(self.as_user(self.staff).get("/api/me/").data["can_enter_results"])

    def test_refused_results(self):
        self.assertEqual(self.enter(self.staff).status_code, 400)  # Avant le coup d'envoi
        self.kick_off()
        self.assertEqual(self.enter(self.staff, home_score=10).status_code, 400)  # 3 essais
        Match.objects.update(status="cancelled")
        self.assertEqual(self.enter(self.staff).status_code, 400)

    def test_surprise_needs_an_answer(self):
        Match.objects.update(surprise_text="Un drop", surprise_gain=3, surprise_loss=2)
        self.bet(self.lea, surprise_accepted=True)
        self.kick_off()
        self.assertEqual(self.enter(self.staff).status_code, 400)
        self.assertEqual(self.enter(self.staff, surprise_happened=False).status_code, 204)
        self.assertEqual(self.points(), 22)

    def test_last_result_settles_the_ranking(self):
        self.rank(self.lea, [self.a, self.b])
        self.kick_off()
        self.enter(self.staff)
        self.assertIsNotNone(self.lea.ranking_bets.get().points)


class PostponedMatchTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.later = timezone.now() + timedelta(days=7)
        self.bet(self.lea)
        self.rank(self.lea, [self.a, self.b])

    def move(self, kickoff, **changes):
        match = Match.objects.get()
        for name, value in {"kickoff": kickoff, **changes}.items():
            setattr(match, name, value)
        match.save()

    def test_postponed_before_kickoff_stays_open(self):
        self.move(self.later)
        self.assertEqual(self.bet(self.lea).status_code, 200)
        self.assertEqual(self.rank(self.lea, [self.b, self.a]).status_code, 200)

    def test_postponed_after_kickoff_stays_closed(self):
        self.kick_off()
        self.move(self.later)
        self.assertEqual(self.bet(self.tom).status_code, 409)
        self.assertEqual(self.rank(self.tom, [self.a, self.b]).status_code, 409)
        data = self.as_user(self.tom).get(self.match_url).data
        self.assertEqual((data["is_open"], data["bets_visible"]), (False, True))
        self.assertEqual(self.as_user(self.tom).get(self.match_url + "bets/").status_code, 200)

    def test_cancelling_the_first_match_does_not_reopen_the_ranking(self):
        Match.objects.create(
            competition=self.competition, stage="J2", kickoff=self.later, home=self.b, away=self.a
        )
        self.kick_off()
        Match.objects.exclude(pk=self.match.pk).update(kickoff=self.later)
        match = Match.objects.get(pk=self.match.pk)
        match.status = Match.Status.CANCELLED
        match.save()
        self.assertEqual(self.rank(self.tom, [self.a, self.b]).status_code, 409)

    def test_organiser_can_undo_a_typing_error(self):
        self.kick_off()
        self.move(self.later)
        self.move(self.later, bets_closed_at=None)
        Competition.objects.update(ranking_closed_at=None)
        self.assertEqual(self.bet(self.tom).status_code, 200)
        self.assertEqual(self.rank(self.tom, [self.a, self.b]).status_code, 200)
