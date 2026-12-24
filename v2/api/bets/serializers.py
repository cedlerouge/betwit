from rest_framework import serializers

from competitions.models import Competition, Match, Nation
from scoring import MatchScore

from .models import MatchBet, RankingBet
from .services import score, visible_odds

MAX_SCORE = 200
MAX_TRIES = MAX_SCORE // 5


class NationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Nation
        fields = ["id", "name", "flag_code"]


class CompetitionSerializer(serializers.ModelSerializer):
    ranking_deadline = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Competition
        fields = ["id", "name", "year", "state", "ranking_deadline"]


class MatchBetSerializer(serializers.ModelSerializer):
    home_score = serializers.IntegerField(min_value=0, max_value=MAX_SCORE)
    away_score = serializers.IntegerField(min_value=0, max_value=MAX_SCORE)
    home_tries = serializers.IntegerField(min_value=0, max_value=MAX_TRIES)
    away_tries = serializers.IntegerField(min_value=0, max_value=MAX_TRIES)
    points = serializers.FloatField(read_only=True)

    class Meta:
        model = MatchBet
        fields = [
            "home_score",
            "away_score",
            "home_tries",
            "away_tries",
            "home_bonus",
            "away_bonus",
            "surprise_accepted",
            "points",
        ]

    def validate(self, attrs):
        try:
            prediction = MatchScore(
                attrs["home_score"],
                attrs["away_score"],
                attrs["home_tries"],
                attrs["away_tries"],
            )
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error
        return {
            "prediction": prediction,
            "home_bonus": attrs.get("home_bonus", ""),
            "away_bonus": attrs.get("away_bonus", ""),
            "surprise_accepted": attrs.get("surprise_accepted", False),
        }


class ResultSerializer(MatchBetSerializer):
    """Mêmes contrôles de score que pour un pari."""

    surprise_happened = serializers.BooleanField(allow_null=True, default=None)

    class Meta(MatchBetSerializer.Meta):
        fields = ["home_score", "away_score", "home_tries", "away_tries", "surprise_happened"]

    def validate(self, attrs):
        return {
            "result": super().validate(attrs)["prediction"],
            "surprise_happened": attrs["surprise_happened"],
        }


class PlayerMatchBetSerializer(MatchBetSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta(MatchBetSerializer.Meta):
        fields = ["username", *MatchBetSerializer.Meta.fields]


class MatchSerializer(serializers.ModelSerializer):
    """Attend `now` dans le contexte et, pour un joueur connecté, `my_bets` préchargé."""

    home = NationSerializer()
    away = NationSerializer()
    is_open = serializers.SerializerMethodField()
    bets_visible = serializers.SerializerMethodField()
    surprise = serializers.SerializerMethodField()
    odds = serializers.SerializerMethodField()
    my_bet = serializers.SerializerMethodField()

    class Meta:
        model = Match
        fields = [
            "id",
            "competition",
            "stage",
            "kickoff",
            "status",
            "is_open",
            "bets_visible",
            "home",
            "away",
            "home_score",
            "away_score",
            "home_tries",
            "away_tries",
            "surprise",
            "odds",
            "my_bet",
        ]

    def get_is_open(self, match):
        return match.is_open(self.context["now"])

    def get_bets_visible(self, match):
        return match.bets_visible(self.context["now"])

    def get_surprise(self, match):
        if not match.surprise_text:
            return None
        return {
            "text": match.surprise_text,
            "gain": match.surprise_gain,
            "loss": match.surprise_loss,
            "happened": match.surprise_happened,
        }

    def get_odds(self, match):
        odds = visible_odds(match, self.context["now"])
        return odds and {outcome.value: float(value) for outcome, value in odds.items()}

    def get_my_bet(self, match):
        bets = getattr(match, "my_bets", [])
        if not bets:
            return None
        details = None
        if bets[0].points is not None:
            details = {name: float(value) for name, value in score(match, bets[0]).details.items()}
        return {**MatchBetSerializer(bets[0]).data, "details": details}


class RankingBetInputSerializer(serializers.Serializer):
    nations = serializers.ListField(
        child=serializers.IntegerField(min_value=1), allow_empty=False, max_length=50
    )
    grand_slam = serializers.BooleanField(default=False)
    lost_every_match = serializers.BooleanField(default=False)


class RankingBetSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")
    nations = serializers.SerializerMethodField()

    class Meta:
        model = RankingBet
        fields = ["username", "nations", "grand_slam", "lost_every_match", "points"]

    def get_nations(self, bet):
        return [line.nation_id for line in bet.lines.all()]


class StandingSerializer(serializers.Serializer):
    nation = NationSerializer()
    played = serializers.IntegerField()
    won = serializers.IntegerField()
    drawn = serializers.IntegerField()
    lost = serializers.IntegerField()
    points_for = serializers.IntegerField()
    points_against = serializers.IntegerField()
    difference = serializers.IntegerField()
    tries_for = serializers.IntegerField()
    points = serializers.IntegerField()


class LeaderboardRowSerializer(serializers.Serializer):
    rank = serializers.IntegerField()
    previous_rank = serializers.IntegerField(allow_null=True)
    username = serializers.CharField(source="user.username")
    points = serializers.FloatField()
    correct_outcomes = serializers.IntegerField()
    exact_gaps = serializers.IntegerField()


class ProgressMatchSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="match.pk")
    kickoff = serializers.DateTimeField(source="match.kickoff")
    home = NationSerializer(source="match.home")
    away = NationSerializer(source="match.away")
    home_score = serializers.IntegerField(source="match.home_score")
    away_score = serializers.IntegerField(source="match.away_score")
    average = serializers.FloatField(allow_null=True)


class ProgressPlayerSerializer(serializers.Serializer):
    username = serializers.CharField()
    points = serializers.ListField(child=serializers.FloatField(allow_null=True))
    ranking = serializers.IntegerField(allow_null=True)


class ProgressSerializer(serializers.Serializer):
    matches = ProgressMatchSerializer(many=True)
    players = ProgressPlayerSerializer(many=True)
