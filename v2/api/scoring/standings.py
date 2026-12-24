"""Classement sportif des nations."""

from collections.abc import Hashable, Iterable
from dataclasses import dataclass

from .match import MatchScore, defensive_bonus, offensive_bonus

MATCHES_PER_NATION = 5


@dataclass(frozen=True)
class FixtureResult:
    home: Hashable
    away: Hashable
    score: MatchScore


@dataclass
class Standing:
    nation: Hashable
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    points_for: int = 0
    points_against: int = 0
    tries_for: int = 0
    points: int = 0

    @property
    def difference(self) -> int:
        return self.points_for - self.points_against

    @property
    def grand_slam(self) -> bool:
        return self.won == MATCHES_PER_NATION

    @property
    def lost_every_match(self) -> bool:
        return self.lost == MATCHES_PER_NATION

    def add(self, scored: int, conceded: int, tries: int) -> None:
        self.played += 1
        self.points_for += scored
        self.points_against += conceded
        self.tries_for += tries
        if scored > conceded:
            self.won += 1
            self.points += 4
        elif scored == conceded:
            self.drawn += 1
            self.points += 2
        else:
            self.lost += 1
        self.points += defensive_bonus(scored, conceded)
        self.points += offensive_bonus(tries)


def standings(results: Iterable[FixtureResult]) -> list[Standing]:
    """Classement trié : points, différence de points, puis essais marqués."""
    table: dict[Hashable, Standing] = {}
    for fixture in results:
        home = table.setdefault(fixture.home, Standing(fixture.home))
        away = table.setdefault(fixture.away, Standing(fixture.away))
        score = fixture.score
        home.add(score.home_score, score.away_score, score.home_tries)
        away.add(score.away_score, score.home_score, score.away_tries)

    for standing in table.values():
        if standing.grand_slam:
            standing.points += 3

    return sorted(
        table.values(),
        key=lambda s: (-s.points, -s.difference, -s.tries_for, str(s.nation)),
    )
