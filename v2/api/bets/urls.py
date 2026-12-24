from django.urls import path

from . import views

urlpatterns = [
    path("competitions/", views.CompetitionListView.as_view()),
    path("competitions/<int:pk>/", views.CompetitionDetailView.as_view()),
    path("competitions/<int:pk>/matches/", views.MatchListView.as_view()),
    path("competitions/<int:pk>/standings/", views.StandingsView.as_view()),
    path("competitions/<int:pk>/leaderboard/", views.LeaderboardView.as_view()),
    path("competitions/<int:pk>/progress/", views.ProgressView.as_view()),
    path("competitions/<int:pk>/ranking-bet/", views.MyRankingBetView.as_view()),
    path("competitions/<int:pk>/ranking-bets/", views.RankingBetListView.as_view()),
    path("matches/<int:pk>/", views.MatchDetailView.as_view()),
    path("matches/<int:pk>/bet/", views.MyMatchBetView.as_view()),
    path("matches/<int:pk>/result/", views.MatchResultView.as_view()),
    path("matches/<int:pk>/stats/", views.MatchStatsView.as_view()),
    path("matches/<int:pk>/bets/", views.MatchBetListView.as_view()),
]
