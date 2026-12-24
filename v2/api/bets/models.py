from django.conf import settings
from django.db import models
from django.db.models import F, Q

from competitions.models import Competition, Match, Nation
from scoring import Bonus, MatchScore


class MatchBet(models.Model):
    class BonusChoice(models.TextChoices):
        NONE = Bonus.NONE.value, "aucun"
        OFFENSIVE = Bonus.OFFENSIVE.value, "offensif"
        DEFENSIVE = Bonus.DEFENSIVE.value, "défensif"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="match_bets"
    )
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="bets")
    home_score = models.PositiveSmallIntegerField()
    away_score = models.PositiveSmallIntegerField()
    home_tries = models.PositiveSmallIntegerField()
    away_tries = models.PositiveSmallIntegerField()
    home_bonus = models.CharField(
        max_length=9, choices=BonusChoice, blank=True, default=BonusChoice.NONE
    )
    away_bonus = models.CharField(
        max_length=9, choices=BonusChoice, blank=True, default=BonusChoice.NONE
    )
    surprise_accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Remplis par bets.services.settle_match, vides tant que le match n'est pas terminé.
    points = models.DecimalField(max_digits=7, decimal_places=2, null=True, editable=False)
    outcome_correct = models.BooleanField(default=False, editable=False)
    gap_exact = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = "pari de match"
        verbose_name_plural = "paris de match"
        constraints = [
            models.UniqueConstraint(fields=["user", "match"], name="one_bet_per_match"),
            models.CheckConstraint(
                condition=Q(home_score__gte=F("home_tries") * 5)
                & Q(away_score__gte=F("away_tries") * 5),
                name="match_bet_possible_tries",
            ),
        ]

    def __str__(self):
        return f"{self.user} : {self.match}"

    @property
    def prediction(self) -> MatchScore:
        return MatchScore(self.home_score, self.away_score, self.home_tries, self.away_tries)


class RankingBet(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ranking_bets"
    )
    competition = models.ForeignKey(
        Competition, on_delete=models.CASCADE, related_name="ranking_bets"
    )
    grand_slam = models.BooleanField("grand chelem de la 1re", default=False)
    lost_every_match = models.BooleanField("dernière sans victoire ni nul", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    points = models.SmallIntegerField(null=True, editable=False)

    class Meta:
        verbose_name = "pari de classement"
        verbose_name_plural = "paris de classement"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "competition"], name="one_ranking_bet_per_competition"
            ),
        ]

    def __str__(self):
        return f"{self.user} : {self.competition}"


class RankingBetLine(models.Model):
    bet = models.ForeignKey(RankingBet, on_delete=models.CASCADE, related_name="lines")
    nation = models.ForeignKey(Nation, on_delete=models.PROTECT, related_name="+")
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["bet", "nation"], name="ranking_nation_once"),
            models.UniqueConstraint(fields=["bet", "position"], name="ranking_position_once"),
        ]

    def __str__(self):
        return f"{self.position}. {self.nation}"
