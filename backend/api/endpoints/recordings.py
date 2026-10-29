from fastapi import File, Form, HTTPException, Response, UploadFile, status

from api.schemas import RecordingResponse, RecordingSource
from src.config import settings
from src.db import recordings
from src.insights import catalog
from src.insights.audio import base_mime

# Browsers report some audio uploads/recordings with a video/* container type.
_EXTRA_AUDIO_TYPES = {"video/webm", "video/mp4", "video/ogg", "application/ogg"}


def not_found(recording_id: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Recording {recording_id} not found")


async def _validate_choices(language: str, model: str, speaker_nativeness: str) -> None:
    if language not in catalog.languages():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unsupported language: {language}")
    if speaker_nativeness not in catalog.speaker_types():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Unsupported speaker type: {speaker_nativeness}")
    await catalog.refresh()
    try:
        catalog.get_model(model)
    except catalog.UnknownModel:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Model not available: {model}")


async def create_recording(
    audio: UploadFile = File(...),
    language: str = Form(...),
    model: str = Form(...),
    speaker_nativeness: str = Form(...),
    source: RecordingSource = Form("recorded"),
    duration_seconds: float | None = Form(None),
) -> RecordingResponse:
    await _validate_choices(language, model, speaker_nativeness)

    content_type = audio.content_type or "application/octet-stream"
    mime = base_mime(content_type)
    if not (mime.startswith("audio/") or mime in _EXTRA_AUDIO_TYPES):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Not an audio file: {content_type}")

    data = await audio.read(settings.MAX_UPLOAD_SIZE + 1)
    if len(data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Audio file is too large")
    if not data:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Audio file is empty")

    doc = await recordings.create(
        audio=data,
        filename=audio.filename or "recording",
        content_type=content_type,
        language=language,
        model=model,
        speaker_nativeness=speaker_nativeness,
        source=source,
        duration_seconds=duration_seconds,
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
