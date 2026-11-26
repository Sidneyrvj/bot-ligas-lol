from dataclasses import dataclass
from functools import cmp_to_key


@dataclass
class StandingRow:
    participant_id: int
    points: int = 0
    wins: int = 0
    losses: int = 0


def compute_standings(
    participant_ids: list[int], matches: list[tuple[int, int, int]]
) -> list[StandingRow]:
    """matches: lista de (player_a_id, player_b_id, winner_id)."""
    rows = {pid: StandingRow(participant_id=pid) for pid in participant_ids}
    for a, b, winner in matches:
        loser = b if winner == a else a
        rows[winner].wins += 1
        rows[winner].points += 3
        rows[loser].losses += 1

    def confronto_direto(x: int, y: int) -> int:
        for a, b, winner in matches:
            if {a, b} == {x, y}:
                return -1 if winner == x else 1
        return 0

    def comparar(r1: StandingRow, r2: StandingRow) -> int:
        if r1.points != r2.points:
            return r2.points - r1.points
        if r1.wins != r2.wins:
            return r2.wins - r1.wins
        return confronto_direto(r1.participant_id, r2.participant_id)

    return sorted(rows.values(), key=cmp_to_key(comparar))
