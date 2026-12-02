from fastapi import HTTPException, UploadFile, status

from src.config import settings
from src.insights.audio import base_mime

# Browsers report some audio uploads/recordings with a video/* container type.
_EXTRA_AUDIO_TYPES = {"video/webm", "video/mp4", "video/ogg", "application/ogg"}


async def read_audio_upload(audio: UploadFile) -> tuple[bytes, str]:
    """Validate type, size and emptiness of an uploaded audio file; return (bytes, content_type)."""
    content_type = audio.content_type or "application/octet-stream"
    mime = base_mime(content_type)
    if not (mime.startswith("audio/") or mime in _EXTRA_AUDIO_TYPES):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Not an audio file: {content_type}")

    data = await audio.read(settings.MAX_UPLOAD_SIZE + 1)
    if len(data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Audio file is too large")
    if not data:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Audio file is empty")
    return data, content_type
