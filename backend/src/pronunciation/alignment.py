"""Align a detected phoneme sequence with the reference sequence (Levenshtein alignment)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

Operation = Literal["match", "substitution", "deletion", "addition"]


@dataclass(frozen=True)
class AlignedPair:
    op: Operation
    # Index in the reference sequence. For an addition this is the insertion point:
    # the extra phoneme was produced before reference[reference_index] (== len(reference) at the end).
    reference_index: int
    detected_index: int | None
    expected: str | None
    produced: str | None


def align(
    reference: list[str],
    detected: list[str],
    same: Callable[[str, str], bool] = lambda a, b: a == b,
) -> list[AlignedPair]:
    n, m = len(reference), len(detected)
    cost = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0] = i
    for j in range(1, m + 1):
        cost[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            diagonal = cost[i - 1][j - 1] + (0 if same(reference[i - 1], detected[j - 1]) else 1)
            cost[i][j] = min(diagonal, cost[i - 1][j] + 1, cost[i][j - 1] + 1)

    pairs: list[AlignedPair] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            matched = same(reference[i - 1], detected[j - 1])
            if cost[i][j] == cost[i - 1][j - 1] + (0 if matched else 1):
                op: Operation = "match" if matched else "substitution"
                pairs.append(AlignedPair(op, i - 1, j - 1, reference[i - 1], detected[j - 1]))
                i, j = i - 1, j - 1
                continue
        if i > 0 and cost[i][j] == cost[i - 1][j] + 1:
            pairs.append(AlignedPair("deletion", i - 1, None, reference[i - 1], None))
            i -= 1
        else:
            pairs.append(AlignedPair("addition", i, j - 1, None, detected[j - 1]))
            j -= 1
    pairs.reverse()
    return pairs
