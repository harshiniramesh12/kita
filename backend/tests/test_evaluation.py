import csv

import pytest

from evaluation import evaluate, metrics
from src.db import pronunciation_references
from src.pronunciation import recognizers
from src.pronunciation.recognizers import PhonemeRecognition
from tests.conftest import make_wav

same = metrics.same_phoneme(ignore_diacritics=True)


def test_edit_distance_counts_each_change():
    assert metrics.edit_distance(list("makan"), list("makan"), same) == 0
    assert metrics.edit_distance(list("makan"), list("makən"), same) == 1  # substitution
    assert metrics.edit_distance(list("makan"), list("makn"), same) == 1  # deletion
    assert metrics.edit_distance(list("makan"), list("maakan"), same) == 1  # addition


def test_mispronounced_positions_ignore_additions():
    assert metrics.mispronounced_positions(list("rama"), list("lama"), same) == {0}
    assert metrics.mispronounced_positions(list("rama"), list("ama"), same) == {0}
    assert metrics.mispronounced_positions(list("rama"), list("ramaa"), same) == set()


def test_diacritics_follow_setting():
    assert metrics.edit_distance(["pʰ"], ["p"], metrics.same_phoneme(True)) == 0
    assert metrics.edit_distance(["pʰ"], ["p"], metrics.same_phoneme(False)) == 1


def test_binary_counts():
    counts = metrics.BinaryCounts()
    for expert_wrong, system_wrong in [(True, True), (True, True), (True, False), (False, True), (False, False)]:
        counts.add(expert_wrong, system_wrong)
    assert (counts.tp, counts.fn, counts.fp, counts.tn) == (2, 1, 1, 1)
    assert counts.accuracy == pytest.approx(3 / 5)
    assert counts.precision == pytest.approx(2 / 3)
    assert counts.recall == pytest.approx(2 / 3)
    assert counts.f1 == pytest.approx(2 / 3)


def test_cohen_kappa():
    assert metrics.cohen_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == pytest.approx(1.0)
    assert metrics.cohen_kappa([1, 1, 0, 0], [1, 0, 1, 0]) == pytest.approx(0.0)
    assert metrics.cohen_kappa([1, 1], [1, 1]) is None  # undefined: one label only
    assert metrics.cohen_kappa([], []) is None


def write_labels(folder, rows):
    with (folder / "labels.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=evaluate.LABEL_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def read_summary(out):
    with (out / "summary.csv").open(encoding="utf-8-sig") as handle:
        return {(row["group"], row["measure"]): row for row in csv.DictReader(handle)}


class ByFileRecognizer:
    """Returns a different recognition per call, in label order."""

    name = "fake"

    def __init__(self, outputs):
        self.outputs = list(outputs)

    async def recognize(self, samples, sample_rate, reference_phonemes):
        return self.outputs.pop(0)


def recognition(phonemes, confidence=0.95):
    return PhonemeRecognition(
        phonemes=phonemes, phoneme_confidences=[confidence] * len(phonemes), confidence=confidence, model="fake"
    )


async def test_evaluate_end_to_end(db, tmp_path, monkeypatch):
    await pronunciation_references.insert(
        pronunciation_references.build_document("ramai", "[ra+mai]", source="test", verification_status="verified")
    )
    for name in ("a.wav", "b.wav", "c.wav"):
        (tmp_path / name).write_bytes(make_wav())
    write_labels(tmp_path, [
        # Expert: correct. System: correct.          -> agree
        {"file": "a.wav", "word": "ramai", "group": "native", "expert_ipa": "[ra+mai]"},
        # Expert: /r/ -> /l/. System: catches it.    -> agree (true positive on /r/)
        {"file": "b.wav", "word": "ramai", "group": "learner", "expert_ipa": "[la+mai]"},
        # Expert: /r/ -> /l/. System: says correct.  -> missed mistake (false negative on /r/)
        {"file": "c.wav", "word": "ramai", "group": "learner", "expert_ipa": "[la+mai]"},
        {"file": "missing.wav", "word": "ramai", "group": "learner", "expert_ipa": "[ra+mai]"},
        {"file": "a.wav", "word": "ramai", "group": "learner", "expert_ipa": ""},
    ])
    fake = ByFileRecognizer([
        recognition(["r", "a", "m", "a", "i"]),
        recognition(["l", "a", "m", "a", "i"]),
        recognition(["r", "a", "m", "a", "i"]),
    ])
    monkeypatch.setattr(recognizers, "get_recognizer", lambda: fake)

    out = tmp_path / "results"
    await evaluate.evaluate(tmp_path, tmp_path / "labels.csv", out)

    summary = read_summary(out)
    assert summary[("all", "recordings")]["value"] == "3"
    assert summary[("all", "word verdict counts")]["value"] == "TP=1 FP=0 FN=1 TN=1"
    assert summary[("all", "/r/ recall")]["value"] == "50.0%"
    assert summary[("all", "/r/ precision")]["value"] == "100.0%"
    assert summary[("native", "phoneme error rate (PER)")]["value"] == "0.0%"
    # c.wav: model "r a m a i" vs expert "l a m a i" = 1 edit; total 1 / 10 learner phonemes.
    assert summary[("learner", "phoneme error rate (PER)")]["value"] == "10.0%"

    with (out / "recordings.csv").open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["agree"] for row in rows] == ["yes", "yes", "no"]
    # Nothing is stored: evaluation never creates attempts.
    assert await db["pronunciation_attempts"].count_documents({}) == 0
