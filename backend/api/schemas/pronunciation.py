from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

VerificationStatus = Literal["pending_review", "verified", "rejected"]
ResultStatus = Literal["correct", "incorrect", "inconclusive"]


class PhonemePosition(BaseModel):
    phoneme: str
    grapheme: str
    segment_index: int = Field(description="0-based index in the reference phoneme sequence")
    syllable_index: int = Field(description="1-based syllable number")
    syllable: str
    syllable_position: Literal["onset", "nucleus", "coda"]
    word_position: Literal["initial", "medial", "final"]


class SpeakerMetadata(BaseModel):
    speaker_id: str | None = None
    gender: str | None = None
    age_range: str | None = None
    native_language: str | None = None
    region: str | None = None


class ReferenceAudioResponse(BaseModel):
    id: str
    reference_id: str
    word: str
    filename: str
    content_type: str
    size_bytes: int
    speaker: SpeakerMetadata
    quality: dict
    verification_status: VerificationStatus
    created_at: datetime
    updated_at: datetime


class PronunciationReferenceResponse(BaseModel):
    id: str
    word: str
    language: str
    pronunciation_standard: str
    ipa_transcription: str
    syllable_transcription: str
    syllable_count: int
    syllable_phonemes: list[list[str]]
    phonemes: list[str]
    target_phonemes: list[str]
    phoneme_positions: list[PhonemePosition]
    reference_audio_path: str | None
    source: str
    verification_status: VerificationStatus
    requires_manual_review: bool
    review_notes: str | None
    created_at: datetime
    updated_at: datetime


class PronunciationReferenceDetail(PronunciationReferenceResponse):
    reference_audio: list[ReferenceAudioResponse]


class PronunciationReferenceUpdate(BaseModel):
    syllable_transcription: str | None = Field(None, description='Syllabified IPA, e.g. "[lo+ri]"')
    verification_status: VerificationStatus | None = None
    requires_manual_review: bool | None = None
    review_notes: str | None = None


class PhonemeErrorResponse(BaseModel):
    error_type: Literal["substitution", "deletion", "addition"]
    expected: str | None
    produced: str | None
    segment_index: int
    syllable_index: int
    syllable: str
    word_position: Literal["initial", "medial", "final"]
    is_target: bool
    confidence: float | None


class RecognitionResponse(BaseModel):
    """What the phoneme model heard. Not a verdict."""

    word: str | None
    reference_phonemes: list[str] | None
    reference_syllable_transcription: str | None
    reference_verification_status: VerificationStatus | None
    phonemes: list[str]
    phoneme_confidences: list[float] | None
    confidence: float | None
    quality_issue: str | None
    model: str
    duration_seconds: float


class VerificationResponse(BaseModel):
    id: str
    word: str
    reference_ipa: str
    reference_syllable_transcription: str
    detected_phonemes: list[str] | None
    error_type: Literal["substitution", "deletion", "addition", "multiple"] | None
    incorrect_phonemes: list[PhonemeErrorResponse]
    confidence: float | None
    result_status: ResultStatus
    inconclusive_reason: str | None
    inconclusive_code: str | None = None
    feedback: str
    feedback_details: list[str]
    model: str
    source: str
    duration_seconds: float
    created_at: datetime
