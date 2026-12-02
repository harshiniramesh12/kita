"""Recordings are always assessed in Bahasa Melayu; no speaker category is collected."""

import pytest

from src.config import settings
from src.insights import catalog, prompts

from tests.conftest import make_wav

FAKE_MODEL = catalog.ModelOption(
    id="gemini:test", label="Test", engine="gemini", model="test", text_provider=None, assesses_audio=True
)


@pytest.fixture
def models(monkeypatch):
    async def no_refresh(force: bool = False) -> None:
        return None

    monkeypatch.setattr(catalog, "refresh", no_refresh)
    monkeypatch.setattr(catalog._cache, "models", [FAKE_MODEL])
    monkeypatch.setattr(catalog._cache, "errors", {})


async def test_create_recording_is_fixed_to_malay(client, models):
    response = await client.post(
        "/api/recordings",
        data={"model": FAKE_MODEL.id, "target_word": "  rumah  ", "source": "uploaded"},
        files={"audio": ("a.wav", make_wav(), "audio/wav")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["language"] == "ms"
    assert body["target_word"] == "rumah"
    assert "speaker_nativeness" not in body


async def test_client_supplied_language_and_speaker_are_ignored(client, models):
    response = await client.post(
        "/api/recordings",
        data={"model": FAKE_MODEL.id, "language": "zh", "speaker_nativeness": "native"},
        files={"audio": ("a.wav", make_wav(), "audio/wav")},
    )
    assert response.status_code == 201
    assert response.json()["language"] == "ms"


async def test_existing_records_with_speaker_field_still_load(client, db):
    from datetime import datetime, timezone

    from bson import ObjectId

    now = datetime.now(timezone.utc)
    legacy = {
        "_id": ObjectId(), "audio_file_id": ObjectId(), "filename": "old.webm", "content_type": "audio/webm",
        "size_bytes": 10, "duration_seconds": 1.0, "language": "en", "model": "x", "speaker_nativeness": "native",
        "source": "recorded", "status": "pending", "error": None, "analysis": None,
        "created_at": now, "updated_at": now,
    }
    await db[settings.RECORDINGS_COLLECTION].insert_one(legacy)
    response = await client.get("/api/recordings")
    assert response.status_code == 200
    [item] = response.json()
    assert item["target_word"] is None and item["filename"] == "old.webm"


async def test_options_offer_no_language_or_speaker_choice(client, models):
    body = (await client.get("/api/options")).json()
    assert "languages" not in body and "speaker_types" not in body
    assert body["pronunciation_language"] == {"value": "ms", "label": "Bahasa Melayu"}
    assert [choice["value"] for choice in body["feedback_languages"]] == ["ms", "en"]


@pytest.mark.parametrize(("feedback", "expected"), [("ms", "Bahasa Melayu"), ("en", "English")])
def test_prompt_assesses_malay_and_writes_feedback_in_interface_language(feedback, expected):
    system = prompts.system_prompt(feedback, "nyanyi")
    assert "spoken Bahasa Melayu" in system
    assert f"overall feedback in {expected}" in system
    assert '"nyanyi"' in system
    lowered = system.lower()
    assert "native" not in lowered and "non-native" not in lowered
