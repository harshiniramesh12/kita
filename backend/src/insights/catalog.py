"""Selector options (languages, speaker types, models).

Models are discovered from the providers for the configured API keys and cached;
only models the keys can actually use are offered.
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Literal

from src.config import settings
from src.insights import discovery

Engine = Literal["gemini", "openai_audio", "whisper"]
TextProvider = Literal["gemini", "openai"]


@dataclass(frozen=True)
class ModelOption:
    id: str
    label: str
    engine: Engine
    model: str
    text_provider: TextProvider | None
    assesses_audio: bool
    available: bool = True


@dataclass
class _Cache:
    models: list[ModelOption] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    refreshed_at: float | None = None


class UnknownModel(ValueError):
    pass


_cache = _Cache()
_lock = asyncio.Lock()


def _build(found: discovery.Discovery) -> list[ModelOption]:
    options = [
        ModelOption(
            id=f"gemini:{m.name}", label=m.label, engine="gemini", model=m.name,
            text_provider=None, assesses_audio=True,
        )
        for m in found.gemini
    ]
    options += [
        ModelOption(
            id=f"openai_audio:{m.name}", label=m.label, engine="openai_audio", model=m.name,
            text_provider=None, assesses_audio=True,
        )
        for m in found.openai_audio
    ]
    whisper_text = [("gemini", m) for m in found.gemini] + [("openai", m) for m in found.openai_text]
    options += [
        ModelOption(
            id=f"whisper:{provider}/{m.name}", label=f"Whisper + {m.label}", engine="whisper", model=m.name,
            text_provider=provider, assesses_audio=False,
        )
        for provider, m in whisper_text
    ]
    return options


async def refresh(force: bool = False) -> None:
    """Re-discover models when forced or when the cache is older than MODEL_CACHE_TTL_SECONDS."""
    async with _lock:
        fresh = (
            _cache.refreshed_at is not None
            and time.monotonic() - _cache.refreshed_at < settings.MODEL_CACHE_TTL_SECONDS
        )
        if fresh and not force:
            return
        found = await discovery.discover()
        _cache.models = _build(found)
        _cache.errors = found.errors
        _cache.refreshed_at = time.monotonic()


def list_models() -> list[ModelOption]:
    return list(_cache.models)


def errors() -> dict[str, str]:
    return dict(_cache.errors)


def get_model(model_id: str) -> ModelOption:
    for option in _cache.models:
        if option.id == model_id:
            return option
    raise UnknownModel(model_id)


def languages() -> dict[str, str]:
    return settings.SUPPORTED_LANGUAGES


def speaker_types() -> dict[str, str]:
    return settings.SPEAKER_TYPES
