"""Local faster-whisper transcription followed by a text LLM (Gemini or OpenAI)."""

import asyncio
from functools import lru_cache

import numpy as np
from faster_whisper import WhisperModel

from src.config import settings
from src.insights import prompts
from src.insights.audio import decode_pcm
from src.insights.engines import gemini, openai_audio
from src.insights.models import AnalysisResult

WHISPER_SAMPLE_RATE = 16000  # fixed by the Whisper model


@lru_cache
def _whisper() -> WhisperModel:
    return WhisperModel(
        settings.WHISPER_MODEL_SIZE,
        device=settings.WHISPER_DEVICE,
        compute_type=settings.WHISPER_COMPUTE_TYPE,
    )


def _transcribe(audio: bytes, language: str) -> tuple[str, list[tuple[str, float]]]:
    # Decode ourselves: Whisper expects 16 kHz float32 samples in [-1, 1].
    samples = decode_pcm(audio, WHISPER_SAMPLE_RATE).astype(np.float32) / 32768.0
    segments, _ = _whisper().transcribe(samples, language=language, word_timestamps=True, vad_filter=True)
    texts: list[str] = []
    words: list[tuple[str, float]] = []
    for segment in segments:
        texts.append(segment.text.strip())
        words.extend((word.word, word.probability) for word in segment.words or [])
    return " ".join(texts).strip(), words


async def analyze(
    text_provider: str, model: str, audio: bytes, language: str, speaker_nativeness: str
) -> AnalysisResult:
    transcript, words = await asyncio.to_thread(_transcribe, audio, language)
    user_prompt = prompts.transcript_user_prompt(transcript, words)
    engine = gemini if text_provider == "gemini" else openai_audio
    return await engine.analyze_text(model, user_prompt, language, speaker_nativeness)
