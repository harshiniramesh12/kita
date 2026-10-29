from fastapi import APIRouter, status

from api.endpoints import analysis, recordings
from api.schemas import RecordingResponse

router = APIRouter(prefix="/recordings", tags=["Recordings"])

router.add_api_route(
    "", recordings.create_recording, methods=["POST"],
    response_model=RecordingResponse, status_code=status.HTTP_201_CREATED,
)
router.add_api_route("", recordings.list_recordings, methods=["GET"], response_model=list[RecordingResponse])
router.add_api_route("/{recording_id}", recordings.get_recording, methods=["GET"], response_model=RecordingResponse)
router.add_api_route("/{recording_id}/audio", recordings.get_recording_audio, methods=["GET"])
router.add_api_route(
    "/{recording_id}", recordings.delete_recording, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT,
)
router.add_api_route(
    "/{recording_id}/analyze", analysis.analyze_recording, methods=["POST"],
    response_model=RecordingResponse, tags=["Insights"],
)
