from django.contrib import admin
from django.db import transaction
from django.utils import timezone

from bets.services import settle_match, settle_rankings

from .models import Competition, Match, Nation

admin.site.register(Nation)
admin.site.register(Competition)


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    """Saisie des résultats : chaque enregistrement recalcule les points."""

    list_display = ("__str__", "competition", "stage", "kickoff", "status")
    list_filter = ("competition", "status")
    readonly_fields = ("odds_home", "odds_draw", "odds_away")

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            super().save_model(request, obj, form, change)
            settle_match(obj)
            settle_rankings(obj.competition)

    def delete_model(self, request, obj):
        with transaction.atomic():
            competition = obj.competition
            competition.freeze_ranking(timezone.now())
            super().delete_model(request, obj)
            settle_rankings(competition)

    def delete_queryset(self, request, queryset):
        with transaction.atomic():
            competitions = list(Competition.objects.filter(matches__in=queryset).distinct())
            for competition in competitions:
                competition.freeze_ranking(timezone.now())
            super().delete_queryset(request, queryset)
            for competition in competitions:
                settle_rankings(competition)
