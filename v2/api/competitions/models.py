from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from scoring import MatchScore, Outcome, Surprise, check_score


class Nation(models.Model):
    name = models.CharField("nom", max_length=50, unique=True)
    flag_code = models.CharField("code du drapeau", max_length=10, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Competition(models.Model):
    class State(models.TextChoices):
        UPCOMING = "upcoming", "À venir"
        ACTIVE = "active", "En cours"
        ARCHIVED = "archived", "Archivée"

    name = models.CharField("nom", max_length=80)
    year = models.PositiveSmallIntegerField("année")
    state = models.CharField("état", max_length=10, choices=State.choices, default=State.UPCOMING)

    class Meta:
        verbose_name = "compétition"
        ordering = ["-year", "name"]
        constraints = [
            models.UniqueConstraint(fields=["name", "year"], name="competition_unique"),
        ]

    def __str__(self):
        return f"{self.name} {self.year}"

    @property
    def ranking_deadline(self):
        """Coup d'envoi du premier match, ou None s'il n'y a pas de match."""
        return self.matches.exclude(status=Match.Status.CANCELLED).aggregate(
            first=models.Min("kickoff")
        )["first"]

    def bets_visible(self, now):
        """Les paris de classement se dévoilent au premier coup d'envoi."""
        deadline = self.ranking_deadline
        return deadline is not None and now >= deadline


class Match(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Prévu"
        FINISHED = "finished", "Terminé"
        CANCELLED = "cancelled", "Annulé"

    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name="matches")
    stage = models.CharField("phase", max_length=40)
    kickoff = models.DateTimeField("coup d'envoi (heure de Paris)")
    home = models.ForeignKey(
        Nation, on_delete=models.PROTECT, related_name="+", verbose_name="domicile"
    )
    away = models.ForeignKey(
        Nation, on_delete=models.PROTECT, related_name="+", verbose_name="extérieur"
    )
    status = models.CharField(
        "état", max_length=10, choices=Status.choices, default=Status.SCHEDULED
    )

    home_score = models.PositiveSmallIntegerField("score domicile", null=True, blank=True)
    away_score = models.PositiveSmallIntegerField("score extérieur", null=True, blank=True)
    home_tries = models.PositiveSmallIntegerField("essais domicile", null=True, blank=True)
    away_tries = models.PositiveSmallIntegerField("essais extérieur", null=True, blank=True)

    surprise_text = models.CharField("pari surprise", max_length=200, blank=True)
    surprise_gain = models.PositiveSmallIntegerField("gain", default=0)
    surprise_loss = models.PositiveSmallIntegerField("perte", default=0)
    surprise_happened = models.BooleanField("réalisé", null=True, blank=True)

    # Cotes figées au premier calcul : supprimer un compte ne les change plus.
    odds_home = models.DecimalField(max_digits=5, decimal_places=2, null=True, editable=False)
    odds_draw = models.DecimalField(max_digits=5, decimal_places=2, null=True, editable=False)
    odds_away = models.DecimalField(max_digits=5, decimal_places=2, null=True, editable=False)

    class Meta:
        verbose_name = "match"
        verbose_name_plural = "matchs"
        ordering = ["kickoff", "id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(home=F("away")),
                name="match_two_nations",
                violation_error_message="Une nation ne peut pas jouer contre elle-même.",
            ),
            models.CheckConstraint(
                condition=~Q(status="finished")
                | Q(
                    home_score__isnull=False,
                    away_score__isnull=False,
                    home_tries__isnull=False,
                    away_tries__isnull=False,
                ),
                name="match_finished_has_result",
                violation_error_message="Un match terminé doit avoir scores et essais.",
            ),
            models.CheckConstraint(
                condition=~Q(status="finished")
                | Q(surprise_text="")
                | Q(surprise_happened__isnull=False),
                name="match_finished_has_surprise",
                violation_error_message="Indiquez si le pari surprise s'est réalisé.",
            ),
        ]

    def __str__(self):
        return f"{self.home} - {self.away}"

    def clean(self):
        for side in ("home", "away"):
            score = getattr(self, f"{side}_score")
            tries = getattr(self, f"{side}_tries")
            if score is not None and tries is not None:
                try:
                    check_score(score, tries)
                except ValueError as error:
                    raise ValidationError({f"{side}_tries": str(error)}) from error

    def is_open(self, now):
        """Les paris ferment à l'heure exacte du coup d'envoi."""
        return self.status == self.Status.SCHEDULED and now < self.kickoff

    def bets_visible(self, now):
        """Les paris de chacun se dévoilent au coup d'envoi."""
        return now >= self.kickoff

    @property
    def result(self) -> MatchScore:
        return MatchScore(self.home_score, self.away_score, self.home_tries, self.away_tries)

    @property
    def surprise(self) -> Surprise | None:
        if not self.surprise_text:
            return None
        return Surprise(self.surprise_gain, self.surprise_loss, self.surprise_happened)

    @property
    def odds(self):
        return {
            Outcome.HOME: self.odds_home,
            Outcome.DRAW: self.odds_draw,
            Outcome.AWAY: self.odds_away,
        }
