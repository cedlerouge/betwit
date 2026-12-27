"""Crée un 6 nations fictif avec ses joueurs et leurs paris, pour une présentation.

Résultats et paris de classement : ceux, réels, de 2020. Les paris de match de
l'époque sont perdus : ils sont générés d'après le classement de chaque joueur.
"""

import csv
from datetime import UTC, datetime, timedelta
from random import Random

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from bets.models import MatchBet, RankingBet, RankingBetLine
from bets.services import enter_result, settle_match, settle_rankings
from circles.models import Circle, Membership
from competitions.management.commands.create_six_nations_2027 import NATIONS
from competitions.management.commands.import_six_nations_history import SOURCE
from competitions.models import Competition, Match, Nation
from scoring import Bonus, MatchScore

RANKING_BETS = SOURCE.with_name("demo_ranking_bets.csv")
NAME, YEAR = "6 nations démo", 2026
EMAIL_DOMAIN = "demo.invalid"
CIRCLE = "Les Piliers de comptoir"
CIRCLE_SIZE = 8
MATCH_DURATION = timedelta(hours=2)

# Coups d'envoi UTC, dans l'ordre des matchs de 2020. La dernière journée se joue
# le 26 à Paris, donc le 27 à Nouméa.
KICKOFFS = [
    "2026-12-11 20:10", "2026-12-12 14:10", "2026-12-13 15:10",
    "2026-12-15 20:10", "2026-12-16 17:40", "2026-12-16 20:10",
    "2026-12-19 14:10", "2026-12-19 16:40", "2026-12-20 15:10",
    "2026-12-22 20:10", "2026-12-23 17:40", "2026-12-23 20:10",
    "2026-12-26 14:10", "2026-12-26 16:40", "2026-12-26 20:10",
    "2027-01-16 20:10",
]  # fmt: skip

# Match inventé, ajouté au calendrier pour garder un pari ouvert pendant la présentation.
FINAL = {
    "stage": "Finale", "home": "Angleterre", "away": "France",
    "home_score": 27, "away_score": 24, "home_tries": 3, "away_tries": 3,
}  # fmt: skip

# Rang du match : texte, gain, perte, réalisé (cohérent avec les résultats de 2020)
SURPRISES = {
    0: ("L'Italie ne marque aucun point", 5, 2, True),
    2: ("Plus de 45 points marqués au total", 3, 2, False),
    3: ("Au moins 5 essais dans le match", 3, 2, True),
    4: ("Moins de 20 points marqués au total", 5, 2, True),
    7: ("Moins de 5 points d'écart à la fin", 4, 2, True),
    10: ("Un carton rouge est distribué", 6, 2, True),
    11: ("Une équipe atteint les 50 points", 5, 2, True),
    12: ("Au moins 30 points marqués au total", 3, 2, False),
    14: ("3 points d'écart ou moins à la fin", 4, 2, False),
    15: ("Chaque équipe marque au moins 3 essais", 4, 2, True),
}

PLAYERS = [
    "Bouclette", "CadrageDeb", "ChandelleMax", "Crampon12", "DropKick", "EnAvant",
    "EssaiCasquette", "Flanker7", "GrandChelem", "GrosPack", "Hakabir", "JeuAuPied",
    "LaFourchette", "LeTalonneur", "LigneArriere", "MauldeRue", "MeleeOuverte", "Mi-temps",
    "NumeroNeuf", "Ovalie", "PassePasse", "PilierGauche", "Plaquage", "PoteauRentrant",
    "QuinzeAZero", "Raffut", "RuckAndRoll", "SousLesPoteaux", "TeteDeMelee", "Touche2Balle",
    "TroisiemeMiTemps", "Transfo", "Vestiaire", "VingtDeux", "XVdeCoeur", "ZoneDenBut",
    "Zigzag",
]  # fmt: skip


def rows(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def side(rng, target):
    """Score réalisable proche de `target`, et ses essais."""
    tries = max(0, round(target / 8.5 + rng.gauss(0, 0.6)))
    score = tries * 5 + 2 * sum(rng.random() < 0.75 for _ in range(tries))
    return score + 3 * max(0, round((target - score) / 3)), tries


def invent_bet(user, match, ranking, may_forget):
    """Pari plausible, toujours le même pour ce joueur et ce match. None : oubli."""
    rng = Random(f"{user.username}/{match.home}/{match.away}")  # noqa: S311
    if rng.random() < 0.08 and may_forget:
        return None
    strength = ranking.index(match.away.name) - ranking.index(match.home.name)
    gap = 3.5 * strength + 2 + rng.gauss(0, 10)
    total = max(abs(gap), rng.gauss(43, 8))
    home_score, home_tries = side(rng, (total + gap) / 2)
    away_score, away_tries = side(rng, (total - gap) / 2)

    def bonus(tries, lost_by):
        if tries >= 4 and rng.random() < 0.7:
            return Bonus.OFFENSIVE.value
        if 1 <= lost_by <= 7 and rng.random() < 0.4:
            return Bonus.DEFENSIVE.value
        return Bonus.NONE.value

    return MatchBet(
        user=user,
        match=match,
        home_score=home_score,
        away_score=away_score,
        home_tries=home_tries,
        away_tries=away_tries,
        home_bonus=bonus(home_tries, away_score - home_score),
        away_bonus=bonus(away_tries, home_score - away_score),
        surprise_accepted=bool(match.surprise_text) and rng.random() < 0.5,
    )


class Command(BaseCommand):
    help = (
        "Crée un 6 nations fictif (11/12/2026 - 16/01/2027), 37 joueurs et leurs paris. "
        "À relancer pour saisir les résultats des matchs joués depuis. Jamais en production."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--player",
            nargs="+",
            default=[],
            metavar="PSEUDO",
            help="comptes existants à faire participer : paris sur les matchs déjà commencés, "
            "les suivants restent à parier",
        )
        parser.add_argument("--delete", action="store_true", help="efface toute la démo")

    @transaction.atomic
    def handle(self, *args, player=(), delete=False, **options):
        if delete:
            Competition.objects.filter(name=NAME, year=YEAR).delete()
            Circle.objects.filter(name=CIRCLE, owner__email__endswith=f"@{EMAIL_DOMAIN}").delete()
            User.objects.filter(email__endswith=f"@{EMAIL_DOMAIN}").delete()
            self.stdout.write("Démo effacée.")
            return

        presenters = []
        for username in player:
            user = User.objects.filter(username__iexact=username).first()
            if user is None:
                raise CommandError(f"Aucun compte « {username} ».")
            presenters.append(user)

        now = timezone.now()
        results = [row for row in rows(SOURCE) if row["year"] == "2020"] + [FINAL]
        competition, matches = self.create_matches(results)
        users = self.create_users()
        self.create_circle(users, presenters)
        users += presenters
        self.create_bets(competition, matches, users, presenters, now)

        for index, (match, row) in enumerate(zip(matches, results, strict=True)):
            over = match.kickoff + MATCH_DURATION <= now
            if match.status == Match.Status.FINISHED:
                # Des joueurs ont pu s'ajouter : la cote compte aussi leurs paris.
                Match.objects.filter(pk=match.pk).update(odds_home=None)
                settle_match(match)
            elif over and match.status == Match.Status.SCHEDULED:
                score = MatchScore(
                    *(int(row[f])
                      for f in ("home_score", "away_score", "home_tries", "away_tries"))
                )  # fmt: skip
                enter_result(match, score, SURPRISES.get(index, (None,))[-1], now)
        settle_rankings(competition)
        finished = competition.matches.filter(status=Match.Status.FINISHED).count()
        self.stdout.write(
            f"{competition} : {len(users)} joueurs, {finished} matchs joués sur {len(matches)}."
        )

    def create_matches(self, results):
        nations = {
            name: Nation.objects.get_or_create(name=name, defaults={"flag_code": code})[0]
            for name, code in NATIONS.items()
        }
        # « En cours » : c'est la compétition que le site affiche d'abord.
        competition, _ = Competition.objects.get_or_create(
            name=NAME, year=YEAR, defaults={"state": Competition.State.ACTIVE}
        )
        matches = []
        for index, (kickoff, row) in enumerate(zip(KICKOFFS, results, strict=True)):
            text, gain, loss, _ = SURPRISES.get(index, ("", 0, 0, None))
            kickoff = datetime.fromisoformat(kickoff).replace(tzinfo=UTC)
            match, _ = Match.objects.get_or_create(
                competition=competition,
                home=nations[row["home"]],
                away=nations[row["away"]],
                defaults={
                    "stage": row.get("stage") or f"Journée {row['day']}",
                    "kickoff": kickoff,
                    "surprise_text": text,
                    "surprise_gain": gain,
                    "surprise_loss": loss,
                },
            )
            if match.kickoff != kickoff:
                # Calendrier changé depuis la création de la démo.
                match.kickoff = kickoff
                Match.objects.filter(pk=match.pk).update(kickoff=kickoff)
            matches.append(match)
        return competition, matches

    def create_users(self):
        users = []
        for number, username in enumerate(PLAYERS, start=1):
            email = f"joueur{number}@{EMAIL_DOMAIN}"
            user = User.objects.filter(email=email).first()
            if user is None:
                # Sans mot de passe : personne ne peut se connecter à ces comptes.
                user = User.objects.create_user(username, email, email_verified=True)
            users.append(user)
        return users

    def create_circle(self, users, presenters):
        circle, _ = Circle.objects.get_or_create(name=CIRCLE, owner=users[0])
        for user in [*users[:CIRCLE_SIZE], *presenters]:
            Membership.objects.get_or_create(circle=circle, user=user)

    def create_bets(self, competition, matches, users, presenters, now):
        lines = rows(RANKING_BETS)
        nations = {nation.name: nation for nation in Nation.objects.all()}
        bets = []
        for index, user in enumerate(users):
            line = lines[index % len(lines)]
            ranking = [
                line[place] for place in ("first", "second", "third", "fourth", "fifth", "sixth")
            ]
            ranking_bet, is_new = RankingBet.objects.get_or_create(
                user=user,
                competition=competition,
                defaults={
                    "grand_slam": line["grand_slam"] == "1",
                    "lost_every_match": line["lost_every_match"] == "1",
                },
            )
            if is_new:
                RankingBetLine.objects.bulk_create(
                    RankingBetLine(bet=ranking_bet, nation=nations[name], position=position)
                    for position, name in enumerate(ranking, start=1)
                )
            else:
                ranking = [line.nation.name for line in ranking_bet.lines.select_related("nation")]
            for match in matches:
                # Les comptes existants parient eux-mêmes, en direct, sur les matchs à venir.
                if user in presenters and match.is_open(now):
                    continue
                bets.append(invent_bet(user, match, ranking, user not in presenters))
        MatchBet.objects.bulk_create([bet for bet in bets if bet], ignore_conflicts=True)
