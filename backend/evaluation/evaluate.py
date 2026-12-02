"""Measure how well the pronunciation check agrees with an expert.

Runs every labelled recording through the same steps as POST /api/pronunciation/verify
(quality gates, phoneme recognition, assessment) and compares the result with the expert's
transcription. Nothing is written to the database. See evaluation/README.md.

Run from the backend folder:
    python -m evaluation.evaluate --make-template <folder>   # create labels.csv
    python -m evaluation.evaluate <folder>                   # run the evaluation
"""

import argparse
import asyncio
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from evaluation import metrics
from src.config import settings
from src.db import client as mongo
from src.db import pronunciation_references
from src.pronunciation import ipa, recognizers, service

AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm", ".ogg", ".flac", ".aac"}
LABEL_COLUMNS = ["file", "word", "speaker_id", "group", "expert_ipa", "notes"]
ALL_GROUPS = "all"


@dataclass
class GroupStats:
    recordings: int = 0
    inconclusive: int = 0
    phoneme_edits: int = 0  # for PER, only where the model produced a recognition
    expert_phonemes: int = 0
    verdict: metrics.BinaryCounts = field(default_factory=metrics.BinaryCounts)
    targets: dict[str, metrics.BinaryCounts] = field(default_factory=lambda: defaultdict(metrics.BinaryCounts))
    target_inconclusive: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    inconclusive_codes: dict[str, int] = field(default_factory=lambda: defaultdict(int))


def read_labels(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    missing = {"file", "word", "expert_ipa"} - set(rows[0].keys() if rows else [])
    if missing:
        sys.exit(f"{path} is missing the column(s): {', '.join(sorted(missing))}")
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    # utf-8-sig so Excel shows IPA symbols correctly.
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def make_template(folder: Path) -> None:
    labels = folder / "labels.csv"
    if labels.exists():
        sys.exit(f"{labels} already exists; not overwriting it.")
    files = sorted(p.name for p in folder.iterdir() if p.suffix.lower() in AUDIO_EXTENSIONS)
    if not files:
        sys.exit(f"No audio files found in {folder}")
    rows = [{"file": name, "word": Path(name).stem.split("_")[0]} for name in files]
    write_csv(labels, rows, LABEL_COLUMNS)
    print(f"Created {labels} with {len(rows)} recordings.")
    print("Fill in word, speaker_id, group (native / learner) and expert_ipa for each row.")


def fmt(value: float | None, percent: bool = True) -> str:
    if value is None:
        return "-"
    return f"{value * 100:.1f}%" if percent else f"{value:.3f}"


async def evaluate(folder: Path, labels_path: Path, out_dir: Path) -> None:
    labels = read_labels(labels_path)
    same = metrics.same_phoneme(settings.PRONUNCIATION_IGNORE_DIACRITICS)
    recognizer = recognizers.get_recognizer()  # raises if PHONEME_RECOGNIZER is not set

    recording_rows: list[dict[str, Any]] = []
    target_rows: list[dict[str, Any]] = []
    stats: dict[str, GroupStats] = defaultdict(GroupStats)
    skipped: list[str] = []
    unverified: set[str] = set()

    for number, label in enumerate(labels, start=1):
        name, word = label["file"].strip(), label["word"].strip()
        expert_raw = (label.get("expert_ipa") or "").strip()
        group = (label.get("group") or "").strip().lower() or "unspecified"
        prefix = f"[{number}/{len(labels)}] {name}"

        if not expert_raw:
            skipped.append(f"{name}: expert_ipa is empty")
            continue
        audio_path = folder / name
        if not audio_path.is_file():
            skipped.append(f"{name}: audio file not found")
            continue
        try:
            reference = await pronunciation_references.get_by_word(word)
        except pronunciation_references.ReferenceNotFound:
            skipped.append(f"{name}: no reference for word '{word}'")
            continue
        try:
            expert = ipa.parse_transcription(expert_raw).phonemes
        except ipa.TranscriptionError as exc:
            skipped.append(f"{name}: expert_ipa '{expert_raw}' is not valid ({exc})")
            continue
        try:
            samples = await asyncio.to_thread(service.decode, audio_path.read_bytes())
        except service.AudioDecodeError as exc:
            skipped.append(f"{name}: {exc}")
            continue

        if not pronunciation_references.is_assessable(reference):
            unverified.add(reference["word"])
        parsed = pronunciation_references.parsed_reference(reference)
        result, recognition = await service.assess_samples(parsed, samples, recognizer)
        print(f"{prefix}: {result.result_status}", flush=True)

        reference_phonemes = parsed.phonemes
        model_phonemes = recognition.phonemes if recognition else []
        expert_correct = metrics.is_correct(reference_phonemes, expert, same)
        decided = result.result_status != "inconclusive"
        edits = metrics.edit_distance(expert, model_phonemes, same) if recognition else None

        for key in (group, ALL_GROUPS):
            s = stats[key]
            s.recordings += 1
            s.inconclusive += not decided
            if not decided:
                s.inconclusive_codes[result.inconclusive_code or "unknown"] += 1
            if edits is not None:
                s.phoneme_edits += edits
                s.expert_phonemes += len(expert)
            if decided:
                s.verdict.add(not expert_correct, result.result_status == "incorrect")

        expert_wrong_at = metrics.mispronounced_positions(reference_phonemes, expert, same)
        system_wrong_at = {e.segment_index for e in result.errors if e.error_type != "addition"}
        for index, phoneme in enumerate(reference_phonemes):
            target = ipa.TARGET_PHONEMES.get(ipa.base_symbol(phoneme))
            if target is None:
                continue
            expert_wrong = index in expert_wrong_at
            system_wrong = (index in system_wrong_at) if decided else None
            for key in (group, ALL_GROUPS):
                if decided:
                    stats[key].targets[target.symbol].add(expert_wrong, bool(system_wrong))
                else:
                    stats[key].target_inconclusive[target.symbol] += 1
            target_rows.append({
                "file": name, "word": reference["word"], "speaker_id": label.get("speaker_id", ""),
                "group": group, "target": target.symbol, "position": index + 1,
                "expert": "wrong" if expert_wrong else "correct",
                "system": "inconclusive" if system_wrong is None else "wrong" if system_wrong else "correct",
                "agree": "" if system_wrong is None else "yes" if system_wrong == expert_wrong else "no",
            })

        recording_rows.append({
            "file": name, "word": reference["word"], "speaker_id": label.get("speaker_id", ""),
            "group": group, "reference_status": reference["verification_status"],
            "reference": " ".join(reference_phonemes), "expert": " ".join(expert),
            "model": " ".join(model_phonemes),
            "model_confidence": fmt(recognition.confidence, False) if recognition else "",
            "phoneme_edits": "" if edits is None else edits,
            "expert_verdict": "correct" if expert_correct else "incorrect",
            "system_verdict": result.result_status,
            "inconclusive_code": result.inconclusive_code or "",
            "agree": "" if not decided else "yes" if (result.result_status == "correct") == expert_correct else "no",
            "notes": label.get("notes", ""),
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "recordings.csv", recording_rows, list(recording_rows[0]) if recording_rows else ["file"])
    write_csv(out_dir / "target_sounds.csv", target_rows, list(target_rows[0]) if target_rows else ["file"])
    summary = summarise(stats)
    write_csv(out_dir / "summary.csv", summary, ["group", "measure", "value", "count", "meaning"])
    report(summary, skipped, unverified, out_dir, recognizer.name)


def summarise(stats: dict[str, GroupStats]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def add(group: str, measure: str, value: str, count: Any, meaning: str) -> None:
        rows.append({"group": group, "measure": measure, "value": value, "count": count, "meaning": meaning})

    order = [ALL_GROUPS] + sorted(key for key in stats if key != ALL_GROUPS)
    for group in order:
        s = stats[group]
        v = s.verdict
        add(group, "recordings", str(s.recordings), s.recordings, "Recordings evaluated")
        add(group, "inconclusive rate", fmt(metrics.ratio(s.inconclusive, s.recordings)), s.inconclusive,
            "System answered 'unclear' instead of correct/incorrect")
        if s.inconclusive_codes:
            reasons = " ".join(f"{code}={n}" for code, n in sorted(s.inconclusive_codes.items()))
            add(group, "inconclusive reasons", reasons, s.inconclusive,
                "mismatch: word unclear or incomplete; low_confidence / low_phoneme_confidence: model unsure; "
                "too_short / silent: recording problem")
        add(group, "phoneme error rate (PER)", fmt(metrics.ratio(s.phoneme_edits, s.expert_phonemes)),
            s.expert_phonemes, "Differences between model phonemes and expert phonemes (lower is better)")
        add(group, "word verdict agreement", fmt(v.accuracy), v.total,
            "Correct/incorrect verdict matches the expert (decided recordings only)")
        add(group, "word verdict kappa", fmt(v.kappa, False), v.total,
            "Cohen's kappa vs expert: <0.2 slight, 0.2-0.4 fair, 0.4-0.6 moderate, 0.6-0.8 substantial, >0.8 almost perfect")
        add(group, "word verdict precision", fmt(v.precision), v.tp + v.fp,
            "When the system says 'incorrect', how often the expert agrees")
        add(group, "word verdict recall", fmt(v.recall), v.tp + v.fn,
            "Of the words the expert marked incorrect, how many the system caught")
        add(group, "word verdict counts", f"TP={v.tp} FP={v.fp} FN={v.fn} TN={v.tn}", v.total,
            "TP caught mistake, FP false alarm, FN missed mistake, TN correctly accepted")
        for symbol in ipa.TARGET_PHONEMES:
            t = s.targets.get(symbol, metrics.BinaryCounts())
            unclear = s.target_inconclusive.get(symbol, 0)
            if t.total == 0 and unclear == 0:
                continue
            name = f"/{symbol}/"
            add(group, f"{name} accuracy", fmt(t.accuracy), t.total, f"System judgement of {name} matches the expert")
            add(group, f"{name} precision", fmt(t.precision), t.tp + t.fp, f"When the system says {name} is wrong, how often it is")
            add(group, f"{name} recall", fmt(t.recall), t.tp + t.fn, f"Of the {name} mistakes the expert heard, how many were caught")
            add(group, f"{name} F1", fmt(t.f1), t.total, "Balance of precision and recall")
            add(group, f"{name} kappa", fmt(t.kappa, False), t.total, "Cohen's kappa vs expert")
            add(group, f"{name} counts", f"TP={t.tp} FP={t.fp} FN={t.fn} TN={t.tn} unclear={unclear}",
                t.total + unclear, "Occurrences of this sound in the evaluated words")
    return rows


def report(summary: list[dict[str, Any]], skipped: list[str], unverified: set[str], out_dir: Path, model: str) -> None:
    print(f"\nModel: {model}   ({datetime.now():%Y-%m-%d %H:%M})")
    current = None
    for row in summary:
        if row["group"] != current:
            current = row["group"]
            print(f"\n== {current} ==")
        print(f"  {row['measure']:<28} {row['value']:>24}   (n={row['count']})")
    if unverified:
        print(f"\nWARNING: {len(unverified)} reference(s) are not verified yet; results for them depend on "
              f"draft IPA: {', '.join(sorted(unverified))}")
    if skipped:
        print(f"\nSkipped {len(skipped)} recording(s):")
        for reason in skipped:
            print(f"  - {reason}")
    print(f"\nResults written to {out_dir}")


async def _with_database(job) -> None:
    await mongo.connect()
    try:
        await job
    finally:
        await mongo.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the pronunciation check with an expert's transcriptions.")
    parser.add_argument("folder", type=Path, help="Folder with the recordings and labels.csv")
    parser.add_argument("--labels", type=Path, help="Labels CSV (default: <folder>/labels.csv)")
    parser.add_argument("--out", type=Path, help="Output folder (default: <folder>/results)")
    parser.add_argument("--make-template", action="store_true", help="Create labels.csv listing the audio files")
    args = parser.parse_args()
    # The Windows console defaults to a code page without IPA symbols.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    folder: Path = args.folder.resolve()
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")
    if args.make_template:
        make_template(folder)
        return
    labels = args.labels or folder / "labels.csv"
    if not labels.is_file():
        sys.exit(f"{labels} not found. Create it with --make-template first.")
    try:
        asyncio.run(_with_database(evaluate(folder, labels, args.out or folder / "results")))
    except recognizers.RecognizerNotConfigured as exc:
        sys.exit(f"{exc}\nSet PHONEME_RECOGNIZER=wav2vec2-espeak in backend/.env.")


if __name__ == "__main__":
    main()
