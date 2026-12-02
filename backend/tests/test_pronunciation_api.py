import pytest

from src.config import settings
from src.pronunciation import feedback, seed
from src.pronunciation.recognizers import PhonemeRecognition

from tests.conftest import make_wav

BASE = "/api/pronunciation"


@pytest.fixture
async def seeded(db):
    await seed.seed()


async def _verify_word(client, word: str):
    await client.patch(f"{BASE}/references/{word}", json={"verification_status": "verified"})


async def _post(client, word="lori", audio=None, content_type="audio/wav"):
    return await client.post(
        f"{BASE}/verify",
        data={"word": word},
        files={"audio": ("rec.wav", make_wav() if audio is None else audio, content_type)},
    )


async def test_list_and_filter_references(client, seeded):
    response = await client.get(f"{BASE}/references")
    assert response.status_code == 200
    assert len(response.json()) == 60
    nasal = (await client.get(f"{BASE}/references", params={"target_phoneme": "ɲ"})).json()
    assert {item["word"] for item in nasal} == {"banyak", "nyamuk", "nyanyi", "minyak"}
    verified = (await client.get(f"{BASE}/references", params={"verification_status": "verified"})).json()
    assert verified == []


async def test_get_reference_by_word(client, seeded):
    response = await client.get(f"{BASE}/references/Banyak")
    assert response.status_code == 200
    body = response.json()
    assert body["ipa_transcription"] == "[baɲaʔ]"
    assert body["syllable_transcription"] == "[ba+ɲaʔ]"
    assert body["phoneme_positions"][0]["grapheme"] == "ny"
    assert body["reference_audio"] == []
    assert (await client.get(f"{BASE}/references/tiada")).status_code == 404


async def test_update_reference(client, seeded):
    response = await client.patch(f"{BASE}/references/lori", json={"verification_status": "verified"})
    assert response.status_code == 200 and response.json()["verification_status"] == "verified"
    bad = await client.patch(f"{BASE}/references/lori", json={"syllable_transcription": "[lo ri]"})
    assert bad.status_code == 422


async def test_reference_audio_upload(client, seeded):
    response = await client.post(
        f"{BASE}/references/lori/audio",
        data={"speaker_id": "spk-1", "native_language": "ms"},
        files={"audio": ("lori.wav", make_wav(), "audio/wav")},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["verification_status"] == "pending_review"
    assert body["quality"]["duration_seconds"] == 1.0
    detail = (await client.get(f"{BASE}/references/lori")).json()
    assert len(detail["reference_audio"]) == 1
    audio = await client.get(f"{BASE}/references/lori/audio/{body['id']}")
    assert audio.status_code == 200 and audio.content == make_wav()


async def test_verify_refuses_unverified_reference(client, seeded, recognizer):
    response = await _post(client, "lori")
    assert response.status_code == 409
    assert "pending_review" in response.json()["detail"]
    assert recognizer.calls == 0


async def test_verify_refuses_reference_flagged_for_manual_review(client, seeded):
    await _verify_word(client, "kole")
    response = await _post(client, "kole")
    assert response.status_code == 409
    assert "manual review" in response.json()["detail"]


async def test_verify_unavailable_without_recognizer(db, seeded, monkeypatch):
    # Real dependency (no override): no recognizer is installed in this project.
    import httpx
    from fastapi import FastAPI

    from api.routers import api_router

    monkeypatch.setattr(settings, "PHONEME_RECOGNIZER", "")
    app = FastAPI()
    app.include_router(api_router, prefix=settings.API_PREFIX)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        await _verify_word(client, "lori")
        response = await _post(client, "lori")
    assert response.status_code == 503
    assert "not available" in response.json()["detail"]


async def test_verify_correct(client, seeded, recognizer):
    await _verify_word(client, "lori")
    recognizer.recognition = PhonemeRecognition(["l", "o", "r", "i"], [0.95, 0.9, 0.92, 0.97], 0.93, "fake")
    response = await _post(client, "lori")
    assert response.status_code == 201
    body = response.json()
    assert body["result_status"] == "correct"
    assert body["reference_ipa"] == "[lori]"
    assert body["detected_phonemes"] == ["l", "o", "r", "i"]
    assert body["error_type"] is None and body["incorrect_phonemes"] == []
    assert body["confidence"] == 0.93
    assert body["feedback"] == feedback.CORRECT


async def test_verify_incorrect(client, seeded, recognizer):
    await _verify_word(client, "bunga")
    recognizer.recognition = PhonemeRecognition(["b", "u", "n", "a"], [0.9, 0.9, 0.85, 0.9], 0.88, "fake")
    body = (await _post(client, "bunga")).json()
    assert body["result_status"] == "incorrect"
    assert body["error_type"] == "substitution"
    [error] = body["incorrect_phonemes"]
    assert error["expected"] == "ŋ" and error["produced"] == "n" and error["syllable_index"] == 2
    assert error["confidence"] == 0.85
    assert body["feedback"].startswith("Sebutan anda belum tepat.")
    assert "/ŋ/" in body["feedback"]


async def test_verify_inconclusive_low_confidence(client, seeded, recognizer):
    await _verify_word(client, "lori")
    recognizer.recognition = PhonemeRecognition(["l", "o", "r", "i"], [0.5, 0.5, 0.5, 0.5], 0.4, "fake")
    body = (await _post(client, "lori")).json()
    assert body["result_status"] == "inconclusive"
    assert body["feedback"] == feedback.INCONCLUSIVE
    assert body["error_type"] is None


async def test_verify_inconclusive_silent_recording(client, seeded, recognizer):
    await _verify_word(client, "lori")
    body = (await _post(client, "lori", audio=make_wav(amplitude=0.0))).json()
    assert body["result_status"] == "inconclusive"
    assert body["confidence"] is None
    assert recognizer.calls == 0  # quality gate stops before the recognizer


async def test_verify_inconclusive_too_short(client, seeded, recognizer):
    await _verify_word(client, "lori")
    body = (await _post(client, "lori", audio=make_wav(seconds=0.1))).json()
    assert body["result_status"] == "inconclusive"
    assert "too short" in body["inconclusive_reason"]
    assert body["inconclusive_code"] == "too_short"


async def test_verify_rejects_non_audio_and_unknown_word(client, seeded):
    assert (await _post(client, "lori", audio=b"hello", content_type="text/plain")).status_code == 415
    assert (await _post(client, "tiada")).status_code == 404


async def test_verify_rejects_undecodable_audio(client, seeded):
    await _verify_word(client, "lori")
    assert (await _post(client, "lori", audio=b"not really audio")).status_code == 422


async def test_history(client, seeded, recognizer):
    await _verify_word(client, "lori")
    await _verify_word(client, "bunga")
    recognizer.recognition = PhonemeRecognition(["l", "o", "r", "i"], None, 0.9, "fake")
    await _post(client, "lori")
    recognizer.recognition = PhonemeRecognition(["b", "u", "ŋ", "a"], None, 0.9, "fake")
    await _post(client, "bunga")
    history = (await client.get(f"{BASE}/history")).json()
    assert [item["word"] for item in history] == ["bunga", "lori"]
    only_lori = (await client.get(f"{BASE}/history", params={"word": "LORI"})).json()
    assert [item["word"] for item in only_lori] == ["lori"]
