from fastapi import APIRouter

from api.routers import options, pronunciation, recordings, settings

api_router = APIRouter()
api_router.include_router(options.router)
api_router.include_router(pronunciation.router)
api_router.include_router(recordings.router)
api_router.include_router(settings.router)

__all__ = ["api_router"]
