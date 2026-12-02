"""Phoneme recognizer interface.

Verification needs a component that turns audio into the phonemes the speaker actually
produced, with confidence values that come from the acoustic model. Ordinary
speech-to-text (Whisper) or LLM transcripts are NOT valid here: a correct word transcript
is not evidence of correct phoneme production.

Available: "wav2vec2-espeak" (src/pronunciation/wav2vec2.py), a pretrained multilingual
phoneme model. Set PHONEME_RECOGNIZER=wav2vec2-espeak in .env to enable it. Other recognizers
(e.g. a model fine-tuned on Malay) can be registered the same way. With no recognizer configured,
/api/pronunciation/verify responds 503 instead of inventing a result.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from src.config import settings


@dataclass(frozen=True)
class PhonemeRecognition:
    phonemes: list[str]  # produced phonemes, in the same IPA symbol set as the references
    phoneme_confidences: list[float] | None  # per produced phoneme, 0-1, from the model
    confidence: float | None  # overall 0-1 confidence reported by the model
    model: str


class PhonemeRecognizer(Protocol):
    name: str

    async def recognize(
        self, samples: np.ndarray, sample_rate: int, reference_phonemes: list[str]
    ) -> PhonemeRecognition:
        """samples: mono float32 in [-1, 1]. reference_phonemes may guide alignment-based
        models but must never be returned as the result without acoustic evidence."""
        ...


class RecognizerNotConfigured(Exception):
    pass


def _wav2vec2_espeak() -> PhonemeRecognizer:
    # Imported lazily so PyTorch is only needed when this recognizer is configured.
    from src.pronunciation.wav2vec2 import get_recognizer as wav2vec2_recognizer

    return wav2vec2_recognizer()


_registry: dict[str, Callable[[], PhonemeRecognizer]] = {"wav2vec2-espeak": _wav2vec2_espeak}


def register(name: str, factory: Callable[[], PhonemeRecognizer]) -> None:
    _registry[name] = factory


def get_recognizer() -> PhonemeRecognizer:
    name = settings.PHONEME_RECOGNIZER.strip()
    if not name:
        raise RecognizerNotConfigured(
            "Phoneme-level pronunciation verification is not available: no phoneme recognizer "
            "is configured (PHONEME_RECOGNIZER is empty)."
        )
    factory = _registry.get(name)
    if factory is None:
        raise RecognizerNotConfigured(f"Unknown phoneme recognizer: {name}")
    return factory()
