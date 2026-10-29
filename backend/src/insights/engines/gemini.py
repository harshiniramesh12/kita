import asyncio

from google.genai import errors as genai_errors
from google.genai import types

from src.config import settings
from src.insights import clients, prompts
from src.insights.audio import ensure_format
from src.insights.models import AnalysisResult

GEMINI_AUDIO_TYPES = {
    "audio/wav", "audio/x-wav", "audio/mp3", "audio/mpeg", "audio/aiff",
    "audio/aac", "audio/ogg", "audio/flac",
}


def _is_transient(exc: Exception) -> bool:
    return isinstance(exc, genai_errors.ServerError) or (
        isinstance(exc, genai_errors.ClientError) and exc.code == 429
    )


async def generate(model: str, system: str, contents: list) -> AnalysisResult:
    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_schema=AnalysisResult,
    )
    for attempt in range(settings.ANALYSIS_MAX_RETRIES + 1):
        try:
            response = await clients.gemini().aio.models.generate_content(
                model=model, contents=contents, config=config
            )
            return prompts.parse_result(response.text or "")
        except Exception as exc:
            # Retry "high demand" (503) and rate limits (429) with exponential backoff.
            if not _is_transient(exc) or attempt == settings.ANALYSIS_MAX_RETRIES:
                raise
            await asyncio.sleep(settings.ANALYSIS_RETRY_BASE_SECONDS * 2**attempt)
    raise RuntimeError("unreachable")


async def analyze_audio(
    model: str, audio: bytes, content_type: str, language: str, speaker_nativeness: str
) -> AnalysisResult:
    data, mime = ensure_format(audio, content_type, GEMINI_AUDIO_TYPES)
    return await generate(
        model,
        prompts.system_prompt(language, speaker_nativeness),
        [types.Part.from_bytes(data=data, mime_type=mime), prompts.audio_user_prompt()],
    )


async def analyze_text(model: str, user_prompt: str, language: str, speaker_nativeness: str) -> AnalysisResult:
    return await generate(model, prompts.system_prompt(language, speaker_nativeness), [user_prompt])
