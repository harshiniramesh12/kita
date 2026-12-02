from collections.abc import Callable

from fastapi import Depends, File, Form, HTTPException, Query, Response, UploadFile, status

from api.endpoints.uploads import read_audio_upload
from api.schemas.pronunciation import (
    PronunciationReferenceDetail,
    PronunciationReferenceResponse,
    PronunciationReferenceUpdate,
    RecognitionResponse,
    ReferenceAudioResponse,
    SpeakerMetadata,
    VerificationResponse,
    VerificationStatus,
)
from api.schemas.recording import RecordingSource
from src.db import pronunciation_attempts, pronunciation_references
from src.insights.audio import base_mime
from src.pronunciation import recognizers, service
from src.pronunciation.ipa import TranscriptionError


def recognizer_provider() -> Callable[[], recognizers.PhonemeRecognizer]:
    """Dependency so tests (or future config) can supply a different recognizer."""
    return recognizers.get_recognizer


def _not_found(word: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"No pronunciation reference for '{word}'")


async def list_references(
    verification_status: VerificationStatus | None = None,
    target_phoneme: str | None = None,
) -> list[PronunciationReferenceResponse]:
    docs = await pronunciation_references.list_all(verification_status, target_phoneme)
    return [PronunciationReferenceResponse.model_validate(doc) for doc in docs]


async def get_reference(word: str) -> PronunciationReferenceDetail:
    try:
        doc = await pronunciation_references.get_by_word(word)
    except pronunciation_references.ReferenceNotFound:
        raise _not_found(word)
    audio = await pronunciation_references.list_audio(doc["id"])
    return PronunciationReferenceDetail.model_validate({**doc, "reference_audio": audio})


async def update_reference(word: str, body: PronunciationReferenceUpdate) -> PronunciationReferenceResponse:
    fields = body.model_dump(exclude_unset=True)
    try:
        doc = await pronunciation_references.update(word, fields)
    except pronunciation_references.ReferenceNotFound:
        raise _not_found(word)
    except (TranscriptionError, ValueError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    return PronunciationReferenceResponse.model_validate(doc)


async def add_reference_audio(
    word: str,
    audio: UploadFile = File(...),
    speaker_id: str | None = Form(None),
    gender: str | None = Form(None),
    age_range: str | None = Form(None),
    native_language: str | None = Form(None),
    region: str | None = Form(None),
) -> ReferenceAudioResponse:
    try:
        reference = await pronunciation_references.get_by_word(word)
    except pronunciation_references.ReferenceNotFound:
        raise _not_found(word)
    data, content_type = await read_audio_upload(audio)
    try:
        quality = service.measure_quality(data)
    except service.AudioDecodeError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    speaker = SpeakerMetadata(
        speaker_id=speaker_id, gender=gender, age_range=age_range, native_language=native_language, region=region
    )
    doc = await pronunciation_references.add_audio(
        reference,
        audio=data,
        filename=audio.filename or f"{reference['word']}-reference",
        content_type=content_type,
        speaker=speaker.model_dump(),
        quality=quality,
    )
    return ReferenceAudioResponse.model_validate(doc)


async def get_reference_audio(word: str, audio_id: str) -> Response:
    try:
        reference = await pronunciation_references.get_by_word(word)
        data, content_type = await pronunciation_references.get_audio(reference["id"], audio_id)
    except pronunciation_references.ReferenceNotFound:
        raise _not_found(word)
    except pronunciation_references.ReferenceAudioNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Reference audio {audio_id} not found")
    return Response(content=data, media_type=base_mime(content_type))


async def verify_pronunciation(
    word: str = Form(...),
    audio: UploadFile = File(...),
    source: RecordingSource = Form("recorded"),
    get_recognizer: Callable[[], recognizers.PhonemeRecognizer] = Depends(recognizer_provider),
) -> VerificationResponse:
    data, content_type = await read_audio_upload(audio)
    try:
        doc = await service.verify(
            word=word,
            audio=data,
            filename=audio.filename or "recording",
            content_type=content_type,
            source=source,
            get_recognizer=get_recognizer,
        )
    except pronunciation_references.ReferenceNotFound:
        raise _not_found(word)
    except service.ReferenceNotAssessable as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    except recognizers.RecognizerNotConfigured as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    except service.AudioDecodeError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    return VerificationResponse.model_validate(doc)


async def recognize_phonemes(
    audio: UploadFile = File(...),
    word: str | None = Form(None),
    get_recognizer: Callable[[], recognizers.PhonemeRecognizer] = Depends(recognizer_provider),
) -> RecognitionResponse:
    data, _ = await read_audio_upload(audio)
    try:
        result = await service.recognize_only(audio=data, word=word, get_recognizer=get_recognizer)
    except recognizers.RecognizerNotConfigured as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    except service.AudioDecodeError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    return RecognitionResponse.model_validate(result)


async def list_history(
    word: str | None = None, limit: int = Query(50, ge=1, le=500)
) -> list[VerificationResponse]:
    word = pronunciation_references.normalize_word(word) if word else None
    docs = await pronunciation_attempts.list_recent(word, limit)
    return [VerificationResponse.model_validate(doc) for doc in docs]
