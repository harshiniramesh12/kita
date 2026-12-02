import logging

from fastapi import HTTPException, status

from api.endpoints.recordings import not_found
from api.schemas import AnalyzeRequest, RecordingResponse
from src.db import recordings
from src.insights import service

logger = logging.getLogger(__name__)


async def analyze_recording(recording_id: str, body: AnalyzeRequest | None = None) -> RecordingResponse:
    model_id = body.model if body else None
    feedback_language = body.feedback_language if body else None
    try:
        doc = await service.analyze_recording(recording_id, model_id, feedback_language)
    except recordings.RecordingNotFound:
        raise not_found(recording_id)
    except service.ModelUnavailable as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    except Exception as exc:
        logger.exception("Analysis failed for recording %s", recording_id)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Analysis failed: {exc}")
    return RecordingResponse.model_validate(doc)
