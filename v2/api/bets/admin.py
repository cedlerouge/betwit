from django.contrib import admin

from .models import MatchBet, RankingBet


class ReadOnlyAdmin(admin.ModelAdmin):
    """L'organisateur consulte les paris mais ne les modifie pas."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(MatchBet)
class MatchBetAdmin(ReadOnlyAdmin):
    list_display = ("user", "match", "home_score", "away_score", "points")
    list_filter = ("match__competition",)


@admin.register(RankingBet)
class RankingBetAdmin(ReadOnlyAdmin):
    list_display = ("user", "competition", "points")
    list_filter = ("competition",)
