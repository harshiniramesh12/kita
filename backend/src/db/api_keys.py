"""Provider API keys: encrypted in MongoDB, cached in memory, falling back to .env."""

import base64
import hashlib
from datetime import datetime, timezone
from typing import Literal

from cryptography.fernet import Fernet, InvalidToken

from src.config import settings
from src.db.client import get_database

Provider = Literal["gemini", "openai"]
PROVIDERS: dict[Provider, str] = {"gemini": "Google Gemini", "openai": "OpenAI"}
KeySource = Literal["database", "env"]

_cache: dict[str, str] = {}


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _collection():
    return get_database()[settings.API_KEYS_COLLECTION]


def _env_key(provider: str) -> str:
    return settings.GEMINI_API_KEY if provider == "gemini" else settings.OPENAI_API_KEY


async def load() -> None:
    """Populate the cache from MongoDB (call on startup)."""
    _cache.clear()
    async for doc in _collection().find():
        try:
            _cache[doc["_id"]] = _fernet().decrypt(doc["encrypted_key"]).decode("utf-8")
        except InvalidToken:
            # Encrypted with a different SECRET_KEY; treat as not set.
            continue


def get(provider: str) -> str:
    """Active key for a provider: database first, then .env. Empty string if none."""
    return _cache.get(provider) or _env_key(provider)


def source(provider: str) -> KeySource | None:
    if provider in _cache:
        return "database"
    return "env" if _env_key(provider) else None


def hint(provider: str) -> str | None:
    key = get(provider)
    return f"••••{key[-4:]}" if len(key) >= 8 else ("••••" if key else None)


async def save(provider: Provider, api_key: str) -> None:
    encrypted = _fernet().encrypt(api_key.encode("utf-8"))
    await _collection().update_one(
        {"_id": provider},
        {"$set": {"encrypted_key": encrypted, "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    _cache[provider] = api_key


async def delete(provider: Provider) -> None:
    await _collection().delete_one({"_id": provider})
    _cache.pop(provider, None)
