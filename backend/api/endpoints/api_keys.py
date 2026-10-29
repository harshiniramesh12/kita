from fastapi import HTTPException, Response, status

from api.schemas import ApiKeyStatus, ApiKeyUpdate
from src.db import api_keys
from src.insights import catalog


def _status(provider: str) -> ApiKeyStatus:
    return ApiKeyStatus(
        provider=provider,
        label=api_keys.PROVIDERS[provider],
        configured=bool(api_keys.get(provider)),
        source=api_keys.source(provider),
        hint=api_keys.hint(provider),
    )


def _validate(provider: str) -> None:
    if provider not in api_keys.PROVIDERS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown provider: {provider}")


async def list_api_keys() -> list[ApiKeyStatus]:
    return [_status(provider) for provider in api_keys.PROVIDERS]


async def save_api_key(provider: str, body: ApiKeyUpdate) -> ApiKeyStatus:
    _validate(provider)
    await api_keys.save(provider, body.api_key.strip())
    await catalog.refresh(force=True)
    return _status(provider)


async def delete_api_key(provider: str) -> Response:
    _validate(provider)
    await api_keys.delete(provider)
    await catalog.refresh(force=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
