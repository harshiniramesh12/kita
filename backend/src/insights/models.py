from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


def _clamp_score(value: int) -> int:
    return max(0, min(100, int(value)))


class GrammarIssue(BaseModel):
    original: str = Field(description="The incorrect phrase exactly as spoken")
    correction: str = Field(description="The corrected phrase")
    explanation: str = Field(description="Why it is wrong, in simple words")


class Grammar(BaseModel):
    is_correct: bool
    score: int = Field(description="0-100 grammar score")
    corrected_text: str = Field(description="The full sentence rewritten correctly")
    issues: list[GrammarIssue]

    @field_validator("score")
    @classmethod
    def clamp_score(cls, value: int) -> int:
        return _clamp_score(value)


class PronunciationIssue(BaseModel):
    word: str = Field(description="Target word that was mispronounced")
    heard_as: str = Field(description="How the speaker actually said it")
    correct_pronunciation: str = Field(description="Syllable-by-syllable respelling of the correct pronunciation, stressed syllable in CAPS")
    ipa: str = Field(description="Correct pronunciation in IPA")
    explanation: str = Field(description="What sound was wrong and why (mouth/tongue position, vowel length, tone, stress)")
    tip: str = Field(description="A concrete practice tip")


class Pronunciation(BaseModel):
    is_well_pronounced: bool
    score: int = Field(description="0-100 pronunciation score")
    summary: str
    issues: list[PronunciationIssue]

    @field_validator("score")
    @classmethod
    def clamp_score(cls, value: int) -> int:
        return _clamp_score(value)


class AnalysisResult(BaseModel):
    """Structured output every engine must return."""

    transcript: str = Field(description="Verbatim transcript of what was said")
    detected_language: str = Field(description="Language actually spoken")
    grammar: Grammar
    pronunciation: Pronunciation
    overall_feedback: str = Field(description="Short encouraging summary with the top priorities to practise")


class Analysis(BaseModel):
    """Stored analysis: engine output + provenance."""

    result: AnalysisResult
    model: str
    feedback_language: str | None = None
    assessed_from: Literal["audio", "transcript"]
    analyzed_at: datetime
