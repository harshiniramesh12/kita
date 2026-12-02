from fastapi import File, Form, HTTPException, Response, UploadFile, status

from api.endpoints.uploads import read_audio_upload
from api.schemas import RecordingResponse, RecordingSource
from src.config import settings
from src.db import recordings
from src.insights import catalog
from src.insights.audio import base_mime


def not_found(recording_id: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Recording {recording_id} not found")


async def _validate_model(model: str) -> None:
    await catalog.refresh()
    try:
        catalog.get_model(model)
    except catalog.UnknownModel:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Model not available: {model}")


async def create_recording(
    audio: UploadFile = File(...),
    model: str = Form(...),
    target_word: str | None = Form(None, max_length=100),
    source: RecordingSource = Form("recorded"),
    duration_seconds: float | None = Form(None),
) -> RecordingResponse:
    """Save a clip for analysis. The assessed language is always Bahasa Melayu."""
    await _validate_model(model)
    data, content_type = await read_audio_upload(audio)
    word = target_word.strip() if target_word else None

    doc = await recordings.create(
        audio=data,
        filename=audio.filename or "recording",
        content_type=content_type,
        language=settings.PRONUNCIATION_LANGUAGE,
        model=model,
        source=source,
        duration_seconds=duration_seconds,
        target_word=word or None,
    )
    return RecordingResponse.model_validate(doc)


async def list_recordings() -> list[RecordingResponse]:
    return [RecordingResponse.model_validate(doc) for doc in await recordings.list_all()]


async def get_recording(recording_id: str) -> RecordingResponse:
    try:
        return RecordingResponse.model_validate(await recordings.get(recording_id))
    except recordings.RecordingNotFound:
        raise not_found(recording_id)


async def get_recording_audio(recording_id: str) -> Response:
    try:
        data, content_type = await recordings.get_audio(recording_id)
    except recordings.RecordingNotFound:
        raise not_found(recording_id)
    return Response(content=data, media_type=base_mime(content_type))


async def delete_recording(recording_id: str) -> Response:
    try:
        await recordings.delete(recording_id)
    except recordings.RecordingNotFound:
        raise not_found(recording_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
