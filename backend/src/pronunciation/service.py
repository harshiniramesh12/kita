"""Pronunciation verification workflow.

1. Retrieve the reference for the selected word (must be verified to be assessable).
2. Decode the uploaded audio and apply recording-quality gates.
3. Recognise the produced phonemes with the configured phoneme recognizer.
4. Align with the reference phonemes; classify substitutions, deletions, additions.
5. Decide correct / incorrect / inconclusive and build feedback.
6. Store the attempt (history).
"""

import asyncio
from collections.abc import Callable
from typing import Any

import numpy as np

from src.config import settings
from src.db import pronunciation_attempts, pronunciation_references
from src.insights.audio import decode_pcm
from src.pronunciation import assessment, feedback, ipa
from src.pronunciation.recognizers import PhonemeRecognition, PhonemeRecognizer


class ReferenceNotAssessable(Exception):
    pass


class AudioDecodeError(Exception):
    pass


def thresholds() -> assessment.Thresholds:
    return assessment.Thresholds(
        min_confidence=settings.PRONUNCIATION_MIN_CONFIDENCE,
        min_phoneme_confidence=settings.PRONUNCIATION_MIN_PHONEME_CONFIDENCE,
        max_error_rate=settings.PRONUNCIATION_MAX_ERROR_RATE,
        ignore_diacritics=settings.PRONUNCIATION_IGNORE_DIACRITICS,
    )


def decode(audio: bytes) -> np.ndarray:
    """Audio file bytes -> mono float32 samples in [-1, 1] at PHONEME_SAMPLE_RATE."""
    try:
        pcm = decode_pcm(audio, settings.PHONEME_SAMPLE_RATE)
    except Exception as exc:
        raise AudioDecodeError(f"Could not decode the audio file: {exc}") from exc
    return pcm.astype(np.float32) / 32768.0


def _quality_problem(samples: np.ndarray) -> assessment.Assessment | None:
    duration = len(samples) / settings.PHONEME_SAMPLE_RATE
    if duration < settings.PRONUNCIATION_MIN_AUDIO_SECONDS:
        return assessment.inconclusive("too_short", "The recording is too short to contain the whole word.")
    rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0
    if rms < settings.PRONUNCIATION_MIN_RMS:
        return assessment.inconclusive("silent", "The recording is silent or too quiet.")
    return None


async def assess_samples(
    parsed: ipa.ParsedTranscription, samples: np.ndarray, recognizer: PhonemeRecognizer
) -> tuple[assessment.Assessment, PhonemeRecognition | None]:
    """Quality gates, recognition and assessment. Shared by verify() and the evaluation script."""
    problem = _quality_problem(samples)
    if problem:
        return problem, None
    recognition = await recognizer.recognize(samples, settings.PHONEME_SAMPLE_RATE, parsed.phonemes)
    return assessment.assess(parsed, recognition, thresholds()), recognition


def _error_dict(error: assessment.PhonemeError) -> dict[str, Any]:
    return {
        "error_type": error.error_type,
        "expected": error.expected,
        "produced": error.produced,
        "segment_index": error.segment_index,
        "syllable_index": error.syllable_index,
        "syllable": error.syllable,
        "word_position": error.word_position,
        "is_target": error.is_target,
        "confidence": error.confidence,
    }


async def verify(
    *,
    word: str,
    audio: bytes,
    filename: str,
    content_type: str,
    source: str,
    get_recognizer: Callable[[], PhonemeRecognizer],
) -> dict[str, Any]:
    reference = await pronunciation_references.get_by_word(word)
    if settings.PRONUNCIATION_REQUIRE_VERIFIED_REFERENCE and not pronunciation_references.is_assessable(reference):
        reason = (
            "it is flagged for manual review"
            if reference.get("requires_manual_review")
            else f"its verification_status is '{reference['verification_status']}'"
        )
        raise ReferenceNotAssessable(
            f"The reference for '{reference['word']}' cannot be used for assessment yet: {reason}. "
            "It must be verified by a reviewer first."
        )

    recognizer = get_recognizer()  # raises RecognizerNotConfigured
    samples = await asyncio.to_thread(decode, audio)
    parsed = pronunciation_references.parsed_reference(reference)
    result, recognition = await assess_samples(parsed, samples, recognizer)
    message = feedback.build(result)

    fields = {
        "reference_id": reference["id"],
        "word": reference["word"],
        "reference_ipa": reference["ipa_transcription"],
        "reference_syllable_transcription": reference["syllable_transcription"],
        "reference_phonemes": parsed.phonemes,
        "detected_phonemes": result.detected_phonemes,
        "phoneme_confidences": recognition.phoneme_confidences if recognition else None,
        "result_status": result.result_status,
        "error_type": result.error_type,
        "incorrect_phonemes": [_error_dict(error) for error in result.errors],
        "confidence": result.confidence,
        "inconclusive_reason": result.inconclusive_reason,
        "inconclusive_code": result.inconclusive_code,
        "feedback": message.message,
        "feedback_details": message.details,
        "model": recognition.model if recognition else recognizer.name,
        "source": source,
        "duration_seconds": round(len(samples) / settings.PHONEME_SAMPLE_RATE, 3),
    }
    return await pronunciation_attempts.create(fields, audio=audio, filename=filename, content_type=content_type)


async def recognize_only(
    *, audio: bytes, word: str | None, get_recognizer: Callable[[], PhonemeRecognizer]
) -> dict[str, Any]:
    """What the phoneme model heard. Gives no correct/incorrect verdict and stores nothing."""
    recognizer = get_recognizer()  # raises RecognizerNotConfigured
    samples = await asyncio.to_thread(decode, audio)
    reference = None
    if word:
        try:
            reference = await pronunciation_references.get_by_word(word)
        except pronunciation_references.ReferenceNotFound:
            reference = None
    problem = _quality_problem(samples)
    recognition = None
    if problem is None:
        recognition = await recognizer.recognize(
            samples, settings.PHONEME_SAMPLE_RATE, reference["phonemes"] if reference else []
        )
    return {
        "word": reference["word"] if reference else (word or None),
        "reference_phonemes": reference["phonemes"] if reference else None,
        "reference_syllable_transcription": reference["syllable_transcription"] if reference else None,
        "reference_verification_status": reference["verification_status"] if reference else None,
        "phonemes": recognition.phonemes if recognition else [],
        "phoneme_confidences": recognition.phoneme_confidences if recognition else None,
        "confidence": recognition.confidence if recognition else None,
        "quality_issue": problem.inconclusive_code if problem else None,
        "model": recognition.model if recognition else recognizer.name,
        "duration_seconds": round(len(samples) / settings.PHONEME_SAMPLE_RATE, 3),
    }


def measure_quality(audio: bytes) -> dict[str, Any]:
    """Measured properties of a reference recording (no subjective rating)."""
    samples = decode(audio)
    rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0
    return {
        "duration_seconds": round(len(samples) / settings.PHONEME_SAMPLE_RATE, 3),
        "rms_dbfs": round(20 * float(np.log10(rms)), 1) if rms > 0 else None,
        "peak": round(float(np.max(np.abs(samples))), 4) if len(samples) else 0.0,
    }
