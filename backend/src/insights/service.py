"""Analyse a stored recording with the selected engine and persist the result."""

from datetime import datetime, timezone
from typing import Any

from src.config import settings
from src.db import recordings
from src.insights import catalog, prompts
from src.insights.engines import gemini, openai_audio, whisper_text
from src.insights.models import Analysis, AnalysisResult


class ModelUnavailable(Exception):
    pass


async def _run(option: catalog.ModelOption, audio: bytes, content_type: str, system: str) -> AnalysisResult:
    if option.engine == "gemini":
        return await gemini.analyze_audio(option.model, audio, content_type, system)
    if option.engine == "openai_audio":
        return await openai_audio.analyze_audio(option.model, audio, content_type, system)
    # Whisper always transcribes in the fixed pronunciation language (Bahasa Melayu).
    return await whisper_text.analyze(
        option.text_provider or "", option.model, audio, settings.PRONUNCIATION_LANGUAGE, system
    )


async def analyze_recording(
    recording_id: str, model_id: str | None = None, feedback_language: str | None = None
) -> dict[str, Any]:
    recording = await recordings.get(recording_id)
    await catalog.refresh()
    requested = model_id or recording["model"]
    try:
        option = catalog.get_model(requested)
    except catalog.UnknownModel:
        raise ModelUnavailable(f"Model {requested} is not available for your API keys; choose another model")

    audio, content_type = await recordings.get_audio(recording_id)
    await recordings.update(recording_id, {"status": "analyzing", "error": None, "model": option.id})
    try:
        system = prompts.system_prompt(
            feedback_language or settings.DEFAULT_FEEDBACK_LANGUAGE, recording.get("target_word")
        )
        result = await _run(option, audio, content_type, system)
    except Exception as exc:
        await recordings.update(recording_id, {"status": "failed", "error": str(exc)})
        raise

    analysis = Analysis(
        result=result,
        model=option.id,
        feedback_language=feedback_language or settings.DEFAULT_FEEDBACK_LANGUAGE,
        assessed_from="audio" if option.assesses_audio else "transcript",
        analyzed_at=datetime.now(timezone.utc),
    )
    return await recordings.update(
        recording_id,
        {"status": "analyzed", "error": None, "analysis": analysis.model_dump(mode="python")},
    )
