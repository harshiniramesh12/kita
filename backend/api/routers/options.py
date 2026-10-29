from fastapi import APIRouter

from api.endpoints import options
from api.schemas import OptionsResponse

router = APIRouter(prefix="/options", tags=["Options"])

router.add_api_route("", options.get_options, methods=["GET"], response_model=OptionsResponse)
