from fastapi import APIRouter, status

from api.endpoints import api_keys
from api.schemas import ApiKeyStatus

router = APIRouter(prefix="/settings", tags=["Settings"])

router.add_api_route("/api-keys", api_keys.list_api_keys, methods=["GET"], response_model=list[ApiKeyStatus])
router.add_api_route("/api-keys/{provider}", api_keys.save_api_key, methods=["PUT"], response_model=ApiKeyStatus)
router.add_api_route(
    "/api-keys/{provider}", api_keys.delete_api_key, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT,
)
