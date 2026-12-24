"""Points d'un pari sur le classement final (6 nations)."""

from collections.abc import Hashable, Sequence

from .standings import Standing


def ranking_points(
    predicted: Sequence[Hashable],
    final: Sequence[Standing],
    grand_slam: bool = False,
    lost_every_match: bool = False,
) -> int:
    """`predicted` liste les nations de la 1re à la dernière place.

    `grand_slam` porte sur la nation placée 1re, `lost_every_match`
    sur celle placée dernière.
    """
    actual = [standing.nation for standing in final]
    if len(predicted) != len(set(predicted)) or set(predicted) != set(actual):
        raise ValueError("Le pari doit classer chaque nation exactement une fois.")

    by_nation = {standing.nation: standing for standing in final}
    points = 2 * sum(p == a for p, a in zip(predicted, actual, strict=True))
    if predicted[0] == actual[0]:
        points += 2
    if list(predicted) == actual:
        points += 15
    if grand_slam:
        points += 3 if by_nation[predicted[0]].grand_slam else -3
    if lost_every_match:
        points += 3 if by_nation[predicted[-1]].lost_every_match else -3
    return points
