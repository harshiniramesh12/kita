from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from api.schemas.analysis import Analysis

RecordingSource = Literal["recorded", "uploaded"]
RecordingStatus = Literal["pending", "analyzing", "analyzed", "failed"]


class RecordingResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    size_bytes: int
    duration_seconds: float | None
    language: str  # always "ms": pronunciation is assessed in Bahasa Melayu only
    model: str
    target_word: str | None = None
    source: RecordingSource
    status: RecordingStatus
    error: str | None
    analysis: Analysis | None
    created_at: datetime
    updated_at: datetime
