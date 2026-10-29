"""Provider SDK clients, keyed by the active API key so key changes take effect immediately."""

from functools import lru_cache

from google import genai
from openai import AsyncOpenAI

from src.db import api_keys


@lru_cache(maxsize=4)
def _gemini(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


@lru_cache(maxsize=4)
def _openai(api_key: str) -> AsyncOpenAI:
    return AsyncOpenAI(api_key=api_key)


def gemini() -> genai.Client:
    return _gemini(api_keys.get("gemini"))


def openai() -> AsyncOpenAI:
    return _openai(api_keys.get("openai"))
