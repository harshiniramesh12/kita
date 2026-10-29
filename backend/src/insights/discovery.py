"""Discover which models the configured API keys can actually use.

Gemini's model list includes models that are listed but closed to new users, so every
candidate is probed with a tiny request; only models that answer are offered.
OpenAI's list is already scoped to the key, so it is filtered but not probed.
"""

import asyncio
import re
from dataclasses import dataclass

from google.genai import errors as genai_errors
from google.genai import types

from src.config import settings
from src.db import api_keys
from src.insights import clients


@dataclass(frozen=True)
class DiscoveredModel:
    name: str
    label: str


@dataclass(frozen=True)
class Discovery:
    gemini: list[DiscoveredModel]
    openai_audio: list[DiscoveredModel]
    openai_text: list[DiscoveredModel]
    errors: dict[str, str]


def _excluded(name: str, patterns: list[str]) -> bool:
    return any(pattern in name for pattern in patterns)


def _sort(models: list[DiscoveredModel]) -> list[DiscoveredModel]:
    """Newest version first; unversioned aliases (e.g. *-latest) last."""

    def key(model: DiscoveredModel):
        match = re.search(r"(\d+(?:\.\d+)?)", model.name)
        return (-float(match.group(1)) if match else 0.0, model.name)

    return sorted(models, key=key)


async def _probe_gemini(name: str) -> bool:
    try:
        await asyncio.wait_for(
            clients.gemini().aio.models.generate_content(
                model=name,
                contents="Reply with OK.",
                config=types.GenerateContentConfig(max_output_tokens=16),
            ),
            timeout=settings.MODEL_PROBE_TIMEOUT_SECONDS,
        )
        return True
    except genai_errors.ClientError as exc:
        # 429 = model exists but is rate limited; anything else 4xx = not usable with this key.
        return exc.code == 429
    except (genai_errors.ServerError, asyncio.TimeoutError):
        # Transient: keep the model rather than hide it.
        return True


async def _discover_gemini() -> list[DiscoveredModel]:
    candidates: list[DiscoveredModel] = []
    async for model in await clients.gemini().aio.models.list():
        name = (model.name or "").removeprefix("models/")
        if (
            name.startswith(settings.GEMINI_MODEL_PREFIX)
            and "generateContent" in (model.supported_actions or [])
            and not _excluded(name, settings.GEMINI_MODEL_EXCLUDE)
        ):
            candidates.append(DiscoveredModel(name=name, label=model.display_name or name))

    usable = await asyncio.gather(*(_probe_gemini(model.name) for model in candidates))
    return _sort([model for model, ok in zip(candidates, usable) if ok])


async def _discover_openai() -> tuple[list[DiscoveredModel], list[DiscoveredModel]]:
    page = await clients.openai().models.list()
    audio: list[DiscoveredModel] = []
    text: list[DiscoveredModel] = []
    for model in page.data:
        name = model.id
        if not name.startswith(settings.OPENAI_MODEL_PREFIX):
            continue
        if "audio" in name and not _excluded(name, settings.OPENAI_AUDIO_MODEL_EXCLUDE):
            audio.append(DiscoveredModel(name=name, label=name))
        elif not _excluded(name, settings.OPENAI_TEXT_MODEL_EXCLUDE):
            text.append(DiscoveredModel(name=name, label=name))
    return _sort(audio), _sort(text)


async def discover() -> Discovery:
    errors: dict[str, str] = {}
    gemini: list[DiscoveredModel] = []
    openai_audio: list[DiscoveredModel] = []
    openai_text: list[DiscoveredModel] = []

    async def run_gemini():
        nonlocal gemini
        try:
            gemini = await _discover_gemini()
        except Exception as exc:
            errors["gemini"] = str(exc)

    async def run_openai():
        nonlocal openai_audio, openai_text
        try:
            openai_audio, openai_text = await _discover_openai()
        except Exception as exc:
            errors["openai"] = str(exc)

    jobs = []
    if api_keys.get("gemini"):
        jobs.append(run_gemini())
    if api_keys.get("openai"):
        jobs.append(run_openai())
    await asyncio.gather(*jobs)
    return Discovery(gemini=gemini, openai_audio=openai_audio, openai_text=openai_text, errors=errors)
