from django.contrib import admin
from django.utils import timezone

from .models import MatchBet, RankingBet

HIDDEN = "masqué"


class BetAdmin(admin.ModelAdmin):
    """L'organisateur voit qui a parié. Le contenu reste masqué jusqu'au coup d'envoi.

    Personne ne modifie ni ne supprime un pari ici : il ne disparaît qu'avec le
    joueur, le match ou la compétition.
    """

    allowed_lookups = ()

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        # Vrai ailleurs, sinon Django refuserait de supprimer un joueur ayant parié.
        own_pages = f"{self.opts.app_label}_{self.opts.model_name}_"
        page = request.resolver_match and request.resolver_match.url_name or ""
        return not page.startswith(own_pages) and super().has_delete_permission(request, obj)

    def lookup_allowed(self, lookup, value, request):
        # Un filtre écrit dans l'adresse (?home_score=24) révélerait un pari masqué.
        return lookup in self.allowed_lookups


@admin.register(MatchBet)
class MatchBetAdmin(BetAdmin):
    list_display = ("user", "match", "score", "tries", "points")
    list_filter = ("match__competition",)
    list_select_related = ("user", "match__home", "match__away")
    allowed_lookups = ("match__competition__id__exact",)
    fields = (
        "user",
        "match",
        "score",
        "tries",
        "bonuses",
        "surprise",
        "points",
        "created_at",
        "updated_at",
    )

    def reveal(self, bet, value):
        return value if bet.match.bets_visible(timezone.now()) else HIDDEN

    @admin.display(description="score")
    def score(self, bet):
        return self.reveal(bet, f"{bet.home_score} – {bet.away_score}")

    @admin.display(description="essais")
    def tries(self, bet):
        return self.reveal(bet, f"{bet.home_tries} – {bet.away_tries}")

    @admin.display(description="bonus")
    def bonuses(self, bet):
        return self.reveal(bet, f"{bet.get_home_bonus_display()} – {bet.get_away_bonus_display()}")

    @admin.display(description="pari surprise")
    def surprise(self, bet):
        return self.reveal(bet, "accepté" if bet.surprise_accepted else "passé")


@admin.register(RankingBet)
class RankingBetAdmin(BetAdmin):
    list_display = ("user", "competition", "points")
    list_filter = ("competition",)
    list_select_related = ("user", "competition")
    allowed_lookups = ("competition__id__exact",)
    fields = ("user", "competition", "ranking", "options", "points", "created_at", "updated_at")

    def reveal(self, bet, value):
        return value if bet.competition.bets_visible(timezone.now()) else HIDDEN

    @admin.display(description="classement")
    def ranking(self, bet):
        return self.reveal(bet, ", ".join(map(str, bet.lines.select_related("nation"))))

    @admin.display(description="options cochées")
    def options(self, bet):
        chosen = [
            self.opts.get_field(name).verbose_name
            for name in ("grand_slam", "lost_every_match")
            if getattr(bet, name)
        ]
        return self.reveal(bet, ", ".join(chosen) or "aucune")
