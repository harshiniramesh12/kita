from typing import Literal

from pydantic import BaseModel

from src.insights.models import Analysis, AnalysisResult

__all__ = ["Analysis", "AnalysisResult", "AnalyzeRequest"]


class AnalyzeRequest(BaseModel):
    model: str | None = None
    # Interface language for the written feedback; the assessed language is always Bahasa Melayu.
    feedback_language: Literal["ms", "en"] | None = None
