from pydantic import BaseModel

from src.insights.models import Analysis, AnalysisResult

__all__ = ["Analysis", "AnalysisResult", "AnalyzeRequest"]


class AnalyzeRequest(BaseModel):
    model: str | None = None
