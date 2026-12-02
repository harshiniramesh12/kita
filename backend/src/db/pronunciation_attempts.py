"""Pronunciation verification attempts (history): result in a collection, audio in GridFS."""

from datetime import datetime, timezone
from typing import Any

from pymongo import DESCENDING

from src.config import settings
from src.db.client import get_audio_bucket, get_database


def _collection():
    return get_database()[settings.PRONUNCIATION_ATTEMPTS_COLLECTION]


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    doc["reference_id"] = str(doc["reference_id"])
    doc["audio_file_id"] = str(doc["audio_file_id"])
    return doc


async def ensure_indexes() -> None:
    await _collection().create_index([("created_at", DESCENDING)])
    await _collection().create_index("word")


async def create(fields: dict[str, Any], *, audio: bytes, filename: str, content_type: str) -> dict[str, Any]:
    audio_file_id = await get_audio_bucket().upload_from_stream(
        filename, audio, metadata={"content_type": content_type, "kind": "pronunciation_attempt"}
    )
    doc = {**fields, "audio_file_id": audio_file_id, "created_at": datetime.now(timezone.utc)}
    result = await _collection().insert_one(doc)
    return _serialize({**doc, "_id": result.inserted_id})


async def list_recent(word: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    query = {"word": word} if word else {}
    cursor = _collection().find(query).sort("created_at", DESCENDING).limit(limit)
    return [_serialize(doc) async for doc in cursor]
