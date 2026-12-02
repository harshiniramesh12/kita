"""Decide correct / incorrect / inconclusive from a phoneme recognition and a reference.

Only evidence reported by the recognizer is used; nothing here invents confidence values.
"""

from dataclasses import dataclass, field
from typing import Literal

from src.pronunciation import ipa
from src.pronunciation.alignment import AlignedPair, align
from src.pronunciation.recognizers import PhonemeRecognition

ResultStatus = Literal["correct", "incorrect", "inconclusive"]
ErrorType = Literal["substitution", "deletion", "addition", "multiple"]
# Stable codes so clients can explain an inconclusive result in their own language.
InconclusiveCode = Literal[
    "no_confidence", "no_speech", "low_confidence", "mismatch", "low_phoneme_confidence", "too_short", "silent"
]


@dataclass(frozen=True)
class Thresholds:
    min_confidence: float  # overall recognizer confidence needed for any verdict
    min_phoneme_confidence: float  # every produced phoneme must reach this for a verdict
    max_error_rate: float  # errors / reference length above this -> wrong or incomplete word
    ignore_diacritics: bool  # compare "t̚" with "t", "pʰ" with "p"


@dataclass(frozen=True)
class PhonemeError:
    error_type: Literal["substitution", "deletion", "addition"]
    expected: str | None
    produced: str | None
    segment_index: int
    syllable_index: int
    syllable: str
    word_position: ipa.WordPosition
    is_target: bool
    confidence: float | None


@dataclass(frozen=True)
class Assessment:
    result_status: ResultStatus
    error_type: ErrorType | None = None
    errors: list[PhonemeError] = field(default_factory=list)
    confidence: float | None = None
    detected_phonemes: list[str] | None = None
    inconclusive_reason: str | None = None
    inconclusive_code: InconclusiveCode | None = None


def inconclusive(
    code: InconclusiveCode, reason: str, recognition: PhonemeRecognition | None = None
) -> Assessment:
    return Assessment(
        result_status="inconclusive",
        confidence=recognition.confidence if recognition else None,
        detected_phonemes=list(recognition.phonemes) if recognition else None,
        inconclusive_reason=reason,
        inconclusive_code=code,
    )


def _error(
    pair: AlignedPair,
    parsed: ipa.ParsedTranscription,
    recognition: PhonemeRecognition,
    targets: dict[str, ipa.TargetPhoneme],
) -> PhonemeError:
    length = len(parsed.phonemes)
    if pair.op == "addition":
        # Describe the extra sound by the syllable it precedes (the last one at the word end).
        location = ipa.locate(parsed, min(pair.reference_index, length - 1))
        word_position: ipa.WordPosition = (
            "initial" if pair.reference_index == 0 else "final" if pair.reference_index >= length else "medial"
        )
    else:
        location = ipa.locate(parsed, pair.reference_index)
        word_position = location["word_position"]

    confidence = recognition.confidence
    if pair.detected_index is not None and recognition.phoneme_confidences is not None:
        confidence = recognition.phoneme_confidences[pair.detected_index]

    involved = [symbol for symbol in (pair.expected, pair.produced) if symbol]
    return PhonemeError(
        error_type=pair.op,  # type: ignore[arg-type]
        expected=pair.expected,
        produced=pair.produced,
        segment_index=pair.reference_index,
        syllable_index=location["syllable_index"],
        syllable=location["syllable"],
        word_position=word_position,
        is_target=any(ipa.base_symbol(symbol) in targets for symbol in involved),
        confidence=confidence,
    )


def assess(
    parsed: ipa.ParsedTranscription,
    recognition: PhonemeRecognition,
    thresholds: Thresholds,
    targets: dict[str, ipa.TargetPhoneme] = ipa.TARGET_PHONEMES,
) -> Assessment:
    if recognition.phoneme_confidences is not None and len(recognition.phoneme_confidences) != len(
        recognition.phonemes
    ):
        raise ValueError("Recognizer returned a different number of phonemes and phoneme confidences")

    if recognition.confidence is None:
        return inconclusive("no_confidence", "The recognizer did not report a confidence score.", recognition)
    if not recognition.phonemes:
        return inconclusive("no_speech", "No speech sounds were detected in the recording.", recognition)
    if recognition.confidence < thresholds.min_confidence:
        return inconclusive("low_confidence", "Recognition confidence is below the configured threshold.", recognition)

    def same(a: str, b: str) -> bool:
        a, b = ipa.normalize(a), ipa.normalize(b)
        return ipa.base_symbol(a) == ipa.base_symbol(b) if thresholds.ignore_diacritics else a == b

    pairs = align(parsed.phonemes, recognition.phonemes, same)
    mismatches = [pair for pair in pairs if pair.op != "match"]

    if len(mismatches) / len(parsed.phonemes) > thresholds.max_error_rate:
        return inconclusive(
            "mismatch",
            "The recording does not clearly contain the selected word, or the word is incomplete.",
            recognition,
        )
    if recognition.phoneme_confidences is not None and any(
        score < thresholds.min_phoneme_confidence for score in recognition.phoneme_confidences
    ):
        return inconclusive(
            "low_phoneme_confidence", "Some sounds could not be recognised with sufficient confidence.", recognition
        )

    errors = [_error(pair, parsed, recognition, targets) for pair in mismatches]
    if not errors:
        return Assessment(
            result_status="correct", confidence=recognition.confidence, detected_phonemes=list(recognition.phonemes)
        )
    kinds = {error.error_type for error in errors}
    return Assessment(
        result_status="incorrect",
        error_type=kinds.pop() if len(kinds) == 1 else "multiple",
        errors=errors,
        confidence=recognition.confidence,
        detected_phonemes=list(recognition.phonemes),
    )
