from gridfs import AsyncGridFSBucket
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from src.config import settings

_client: AsyncMongoClient | None = None


async def connect() -> None:
    global _client
    if _client is None:
        _client = AsyncMongoClient(settings.MONGODB_URL, tz_aware=True)
        await _client.admin.command("ping")
        await get_database()[settings.RECORDINGS_COLLECTION].create_index("created_at")


async def close() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None


async def ping() -> bool:
    if _client is None:
        return False
    try:
        await _client.admin.command("ping")
        return True
    except Exception:
        return False


def get_database() -> AsyncDatabase:
    if _client is None:
        raise RuntimeError("MongoDB client is not connected")
    return _client[settings.MONGODB_DB_NAME]


def get_audio_bucket() -> AsyncGridFSBucket:
    return AsyncGridFSBucket(get_database(), bucket_name=settings.AUDIO_BUCKET)
