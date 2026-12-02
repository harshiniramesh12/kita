"""Shared fixtures.

Database tests run against a throwaway database (kita-db-test-<random>) on the configured
MongoDB server and drop it afterwards; the real application database is never touched.
They are skipped when MongoDB is unreachable.
"""

import io
import uuid
import wave

import httpx
import numpy as np
import pytest
from fastapi import FastAPI

from api.endpoints.pronunciation import recognizer_provider
from api.routers import api_router
from src.config import settings
from src.db import client as mongo
from src.db import pronunciation_attempts, pronunciation_references
from src.pronunciation.recognizers import PhonemeRecognition


@pytest.fixture
async def db(monkeypatch):
    monkeypatch.setattr(settings, "MONGODB_DB_NAME", f"kita-db-test-{uuid.uuid4().hex[:12]}")
    monkeypatch.setattr(settings, "MONGODB_URL", f"{settings.MONGODB_URL.rstrip('/')}/?serverSelectionTimeoutMS=3000")
    try:
        await mongo.connect()
    except Exception as exc:
        await mongo.close()
        pytest.skip(f"MongoDB not available: {exc}")
    await pronunciation_references.ensure_indexes()
    await pronunciation_attempts.ensure_indexes()
    database = mongo.get_database()
    try:
        yield database
    finally:
        await database.client.drop_database(settings.MONGODB_DB_NAME)
        await mongo.close()


class FakeRecognizer:
    """Stands in for a real phoneme model in tests; returns a fixed recognition."""

    name = "fake-recognizer"

    def __init__(self, recognition: PhonemeRecognition | None = None):
        self.recognition = recognition
        self.calls = 0

    async def recognize(self, samples, sample_rate, reference_phonemes):
        self.calls += 1
        assert self.recognition is not None, "test did not set a recognition"
        return self.recognition


@pytest.fixture
def recognizer():
    return FakeRecognizer()


@pytest.fixture
async def client(db, recognizer):
    app = FastAPI()
    app.include_router(api_router, prefix=settings.API_PREFIX)
    app.dependency_overrides[recognizer_provider] = lambda: (lambda: recognizer)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        yield http


def make_wav(seconds: float = 1.0, amplitude: float = 0.2, sample_rate: int = 16000) -> bytes:
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    samples = (amplitude * np.sin(2 * np.pi * 220 * t) * 32767).astype(np.int16)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(samples.tobytes())
    return buffer.getvalue()
