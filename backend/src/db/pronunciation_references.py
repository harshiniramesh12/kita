"""Pronunciation references (one per word + pronunciation standard) and their reference audio.

Reference audio lives in its own collection (many recordings per reference, each with speaker
metadata, quality and verification status); the audio bytes go to the shared GridFS bucket.
"""

from datetime import datetime, timezone
from typing import Any, Literal

from bson import ObjectId
from bson.errors import InvalidId
from gridfs.errors import NoFile
from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from src.config import settings
from src.db.client import get_audio_bucket, get_database
from src.pronunciation import ipa

LANGUAGE = "ms-MY"
STANDARD_MALAY = "standard_malay"
VerificationStatus = Literal["pending_review", "verified", "rejected"]
VERIFICATION_STATUSES: tuple[str, ...] = ("pending_review", "verified", "rejected")

# Fields a reviewer may change; derived fields are recomputed from the transcription.
EDITABLE_FIELDS = {"syllable_transcription", "verification_status", "requires_manual_review", "review_notes", "source"}


class ReferenceNotFound(Exception):
    pass


class DuplicateReference(Exception):
    pass


class ReferenceAudioNotFound(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _collection():
    return get_database()[settings.PRONUNCIATION_REFERENCES_COLLECTION]


def _audio_collection():
    return get_database()[settings.PRONUNCIATION_REFERENCE_AUDIO_COLLECTION]


def normalize_word(word: str) -> str:
    return ipa.normalize(word).lower()


def _serialize(doc: dict[str, Any]) -> dict[str, Any]:
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    return doc


def _serialize_audio(doc: dict[str, Any]) -> dict[str, Any]:
    doc = _serialize(doc)
    doc["reference_id"] = str(doc["reference_id"])
    doc["audio_file_id"] = str(doc["audio_file_id"])
    return doc


def derived_fields(syllable_transcription: str) -> dict[str, Any]:
    """Everything computed from the syllabified IPA transcription."""
    parsed = ipa.parse_transcription(syllable_transcription)
    targets, positions = ipa.target_phoneme_positions(parsed)
    return {
        "ipa_transcription": parsed.ipa_transcription,
        "syllable_transcription": parsed.syllable_transcription,
        "syllable_count": parsed.syllable_count,
        "syllable_phonemes": parsed.syllable_phonemes,
        "phonemes": parsed.phonemes,
        "target_phonemes": targets,
        "phoneme_positions": positions,
    }


def parsed_reference(reference: dict[str, Any]) -> ipa.ParsedTranscription:
    return ipa.parse_transcription(reference["syllable_transcription"])


def is_assessable(reference: dict[str, Any]) -> bool:
    return reference["verification_status"] == "verified" and not reference.get("requires_manual_review", False)


def build_document(
    word: str,
    syllable_transcription: str,
    *,
    source: str,
    verification_status: VerificationStatus = "pending_review",
    requires_manual_review: bool = False,
    review_notes: str | None = None,
    language: str = LANGUAGE,
    pronunciation_standard: str = STANDARD_MALAY,
) -> dict[str, Any]:
    if verification_status not in VERIFICATION_STATUSES:
        raise ValueError(f"Invalid verification_status: {verification_status}")
    now = _now()
    return {
        "word": normalize_word(word),
        "language": language,
        "pronunciation_standard": pronunciation_standard,
        **derived_fields(syllable_transcription),
        "reference_audio_path": None,
        "source": source,
        "verification_status": verification_status,
        "requires_manual_review": requires_manual_review,
        "review_notes": review_notes,
        "created_at": now,
        "updated_at": now,
    }


async def ensure_indexes() -> None:
    await _collection().create_index(
        [("word", ASCENDING), ("pronunciation_standard", ASCENDING)],
        unique=True,
        name="word_standard_unique",
    )
    await _collection().create_index("verification_status")
    await _collection().create_index("target_phonemes")
    # Not unique: a word may have many reference recordings.
    await _audio_collection().create_index("reference_id")


async def insert(doc: dict[str, Any]) -> dict[str, Any]:
    try:
        result = await _collection().insert_one(dict(doc))
    except DuplicateKeyError:
        raise DuplicateReference(f"{doc['word']} ({doc['pronunciation_standard']})")
    return _serialize({**doc, "_id": result.inserted_id})


async def insert_if_absent(doc: dict[str, Any]) -> bool:
    """Insert only when no record exists for word + standard. Existing records, verified or
    not, are never modified. Returns True if a record was inserted."""
    result = await _collection().update_one(
        {"word": doc["word"], "pronunciation_standard": doc["pronunciation_standard"]},
        {"$setOnInsert": doc},
        upsert=True,
    )
    return result.upserted_id is not None


async def list_all(
    verification_status: str | None = None,
    target_phoneme: str | None = None,
    pronunciation_standard: str = STANDARD_MALAY,
) -> list[dict[str, Any]]:
    query: dict[str, Any] = {"pronunciation_standard": pronunciation_standard}
    if verification_status:
        query["verification_status"] = verification_status
    if target_phoneme:
        query["target_phonemes"] = ipa.normalize(target_phoneme)
    cursor = _collection().find(query).sort("word", ASCENDING)
    return [_serialize(doc) async for doc in cursor]


async def get_by_word(word: str, pronunciation_standard: str = STANDARD_MALAY) -> dict[str, Any]:
    doc = await _collection().find_one(
        {"word": normalize_word(word), "pronunciation_standard": pronunciation_standard}
    )
    if doc is None:
        raise ReferenceNotFound(word)
    return _serialize(doc)


async def update(word: str, fields: dict[str, Any], pronunciation_standard: str = STANDARD_MALAY) -> dict[str, Any]:
    unknown = set(fields) - EDITABLE_FIELDS
    if unknown:
        raise ValueError(f"Fields cannot be edited: {', '.join(sorted(unknown))}")
    if "verification_status" in fields and fields["verification_status"] not in VERIFICATION_STATUSES:
        raise ValueError(f"Invalid verification_status: {fields['verification_status']}")
    changes = dict(fields)
    if "syllable_transcription" in changes:
        changes.update(derived_fields(changes["syllable_transcription"]))
    changes["updated_at"] = _now()
    doc = await _collection().find_one_and_update(
        {"word": normalize_word(word), "pronunciation_standard": pronunciation_standard},
        {"$set": changes},
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        raise ReferenceNotFound(word)
    return _serialize(doc)


# ---- Reference audio ----


async def add_audio(
    reference: dict[str, Any],
    *,
    audio: bytes,
    filename: str,
    content_type: str,
    speaker: dict[str, Any],
    quality: dict[str, Any],
) -> dict[str, Any]:
    audio_file_id = await get_audio_bucket().upload_from_stream(
        filename, audio, metadata={"content_type": content_type, "kind": "pronunciation_reference"}
    )
    now = _now()
    doc = {
        "reference_id": ObjectId(reference["id"]),
        "word": reference["word"],
        "audio_file_id": audio_file_id,
        "filename": filename,
        "content_type": content_type,
        "size_bytes": len(audio),
        "speaker": speaker,
        "quality": quality,
        "verification_status": "pending_review",
        "created_at": now,
        "updated_at": now,
    }
    result = await _audio_collection().insert_one(doc)
    return _serialize_audio({**doc, "_id": result.inserted_id})


async def list_audio(reference_id: str) -> list[dict[str, Any]]:
    cursor = _audio_collection().find({"reference_id": ObjectId(reference_id)}).sort("created_at", ASCENDING)
    return [_serialize_audio(doc) async for doc in cursor]


async def get_audio(reference_id: str, audio_id: str) -> tuple[bytes, str]:
    try:
        doc = await _audio_collection().find_one({"_id": ObjectId(audio_id), "reference_id": ObjectId(reference_id)})
    except (InvalidId, TypeError):
        raise ReferenceAudioNotFound(audio_id)
    if doc is None:
        raise ReferenceAudioNotFound(audio_id)
    try:
        stream = await get_audio_bucket().open_download_stream(doc["audio_file_id"])
    except NoFile:
        raise ReferenceAudioNotFound(audio_id)
    return await stream.read(), doc["content_type"]
