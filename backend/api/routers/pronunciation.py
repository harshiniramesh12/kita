from fastapi import APIRouter, status

from api.endpoints import pronunciation
from api.schemas.pronunciation import (
    PronunciationReferenceDetail,
    PronunciationReferenceResponse,
    RecognitionResponse,
    ReferenceAudioResponse,
    VerificationResponse,
)

router = APIRouter(prefix="/pronunciation", tags=["Pronunciation"])

router.add_api_route(
    "/references", pronunciation.list_references, methods=["GET"],
    response_model=list[PronunciationReferenceResponse],
)
router.add_api_route(
    "/references/{word}", pronunciation.get_reference, methods=["GET"],
    response_model=PronunciationReferenceDetail,
)
router.add_api_route(
    "/references/{word}", pronunciation.update_reference, methods=["PATCH"],
    response_model=PronunciationReferenceResponse,
)
router.add_api_route(
    "/references/{word}/audio", pronunciation.add_reference_audio, methods=["POST"],
    response_model=ReferenceAudioResponse, status_code=status.HTTP_201_CREATED,
)
router.add_api_route("/references/{word}/audio/{audio_id}", pronunciation.get_reference_audio, methods=["GET"])
router.add_api_route(
    "/verify", pronunciation.verify_pronunciation, methods=["POST"],
    response_model=VerificationResponse, status_code=status.HTTP_201_CREATED,
)
router.add_api_route(
    "/recognize", pronunciation.recognize_phonemes, methods=["POST"], response_model=RecognitionResponse,
)
router.add_api_route(
    "/history", pronunciation.list_history, methods=["GET"], response_model=list[VerificationResponse],
)
