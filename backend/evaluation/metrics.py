"""Accuracy measures for comparing the system with an expert's transcription.

Pure functions only (no audio, model or database), so they can be unit-tested.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from src.pronunciation import ipa
from src.pronunciation.alignment import align

Same = Callable[[str, str], bool]


def same_phoneme(ignore_diacritics: bool) -> Same:
    """Phoneme equality used by the app (src/pronunciation/assessment.py)."""

    def same(a: str, b: str) -> bool:
        a, b = ipa.normalize(a), ipa.normalize(b)
        return ipa.base_symbol(a) == ipa.base_symbol(b) if ignore_diacritics else a == b

    return same


def edit_distance(reference: list[str], hypothesis: list[str], same: Same) -> int:
    """Substitutions + deletions + additions needed to turn reference into hypothesis."""
    return sum(1 for pair in align(reference, hypothesis, same) if pair.op != "match")


def mispronounced_positions(reference: list[str], produced: list[str], same: Same) -> set[int]:
    """Reference positions that were substituted or deleted in `produced`."""
    return {
        pair.reference_index
        for pair in align(reference, produced, same)
        if pair.op in ("substitution", "deletion")
    }


def is_correct(reference: list[str], produced: list[str], same: Same) -> bool:
    return edit_distance(reference, produced, same) == 0


@dataclass
class BinaryCounts:
    """Positive class = "mispronounced". Truth comes from the expert, prediction from the system."""

    tp: int = 0  # expert: wrong,   system: wrong
    fp: int = 0  # expert: correct, system: wrong   (student unfairly marked wrong)
    fn: int = 0  # expert: wrong,   system: correct (mistake missed)
    tn: int = 0  # expert: correct, system: correct

    def add(self, expert_wrong: bool, system_wrong: bool) -> None:
        if expert_wrong and system_wrong:
            self.tp += 1
        elif system_wrong:
            self.fp += 1
        elif expert_wrong:
            self.fn += 1
        else:
            self.tn += 1

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.fn + self.tn

    @property
    def accuracy(self) -> float | None:
        return ratio(self.tp + self.tn, self.total)

    @property
    def precision(self) -> float | None:
        return ratio(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float | None:
        return ratio(self.tp, self.tp + self.fn)

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.recall
        return None if p is None or r is None or p + r == 0 else 2 * p * r / (p + r)

    @property
    def kappa(self) -> float | None:
        return cohen_kappa(
            [True] * self.tp + [False] * self.fp + [True] * self.fn + [False] * self.tn,
            [True] * self.tp + [True] * self.fp + [False] * self.fn + [False] * self.tn,
        )


def ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def cohen_kappa(rater_a: Iterable, rater_b: Iterable) -> float | None:
    """Agreement between two raters corrected for chance. None when undefined."""
    a, b = list(rater_a), list(rater_b)
    if len(a) != len(b):
        raise ValueError("Both raters must label the same items")
    if not a:
        return None
    labels = set(a) | set(b)
    observed = sum(x == y for x, y in zip(a, b)) / len(a)
    expected = sum((a.count(label) / len(a)) * (b.count(label) / len(b)) for label in labels)
    if expected == 1:
        return None  # both raters used a single identical label: kappa is undefined
    return (observed - expected) / (1 - expected)
