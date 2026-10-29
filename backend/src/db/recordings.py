"""Recordings repository: audio bytes in GridFS, metadata in the recordings collection."""

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from gridfs.errors import NoFile

from src.config import settings
from src.db.client import get_audio_bucket, get_database


class RecordingNotFound(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _object_id(recording_id: str) -> ObjectId:
    try:
        return ObjectId(recording_id)
    except (InvalidId, TypeError):
        raise RecordingNotFound(recording_id)


def _collection():
    return get_database()[settings.RECORDINGS_COLLECTION]


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    doc["audio_file_id"] = str(doc["audio_file_id"])
    return doc


async def create(
    *,
    audio: bytes,
    filename: str,
    content_type: str,
    language: str,
    model: str,
    speaker_nativeness: str,
    source: str,
    duration_seconds: float | None,
) -> dict[str, Any]:
    audio_file_id = await get_audio_bucket().upload_from_stream(
        filename, audio, metadata={"content_type": content_type}
    )
    now = _now()
    doc = {
        "audio_file_id": audio_file_id,
        "filename": filename,
        "content_type": content_type,
        "size_bytes": len(audio),
        "duration_seconds": duration_seconds,
        "language": language,
        "model": model,
        "speaker_nativeness": speaker_nativeness,
        "source": source,
        "status": "pending",
        "error": None,
        "analysis": None,
        "created_at": now,
        "updated_at": now,
    }
    result = await _collection().insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize(doc)


async def list_all() -> list[dict[str, Any]]:
    cursor = _collection().find().sort("created_at", -1)
    return [_serialize(doc) async for doc in cursor]


async def get(recording_id: str) -> dict[str, Any]:
    doc = await _collection().find_one({"_id": _object_id(recording_id)})
    if doc is None:
        raise RecordingNotFound(recording_id)
    return _serialize(doc)


async def get_audio(recording_id: str) -> tuple[bytes, str]:
    recording = await get(recording_id)
    try:
        stream = await get_audio_bucket().open_download_stream(ObjectId(recording["audio_file_id"]))
    except NoFile:
        raise RecordingNotFound(recording_id)
    return await stream.read(), recording["content_type"]


async def update(recording_id: str, fields: dict[str, Any]) -> dict[str, Any]:
    fields = {**fields, "updated_at": _now()}
    doc = await _collection().find_one_and_update(
        {"_id": _object_id(recording_id)},
        {"$set": fields},
        return_document=True,
    )
    if doc is None:
        raise RecordingNotFound(recording_id)
    return _serialize(doc)


async def delete(recording_id: str) -> None:
    doc = await _collection().find_one_and_delete({"_id": _object_id(recording_id)})
    if doc is None:
        raise RecordingNotFound(recording_id)
    try:
        await get_audio_bucket().delete(doc["audio_file_id"])
    except NoFile:
        pass
