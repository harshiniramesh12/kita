"""Phoneme recognizer using a pretrained multilingual wav2vec2 phoneme model (CTC, eSpeak IPA).

Default model: facebook/wav2vec2-xlsr-53-espeak-cv-ft. It was not trained specifically on Malay,
so its accuracy must be measured on Malay recordings before results are relied on.
Confidences are the model's own CTC probabilities (not calibrated).
"""

import asyncio
import json
import threading
from functools import lru_cache

import numpy as np

from src.config import settings
from src.pronunciation.phoneme_decoding import ctc_greedy_decode, to_reference_phonemes
from src.pronunciation.recognizers import PhonemeRecognition

_SPECIAL = {"<pad>", "<s>", "</s>", "<unk>", "|", ""}
_load_lock = threading.Lock()


class Wav2Vec2PhonemeRecognizer:
    def __init__(self, model_id: str):
        self.model_id = model_id
        self.name = f"wav2vec2:{model_id}"
        self._model = None
        self._extractor = None
        self._id_to_token: dict[int, str] = {}
        self._blank_id = 0

    def load(self) -> None:
        """Download (first time) and load the model. Safe to call more than once."""
        with _load_lock:
            if self._model is not None:
                return
            import torch
            from huggingface_hub import hf_hub_download
            from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC

            if settings.PHONEME_TORCH_THREADS > 0:
                torch.set_num_threads(settings.PHONEME_TORCH_THREADS)
            with open(hf_hub_download(self.model_id, "vocab.json"), encoding="utf-8") as handle:
                vocab = json.load(handle)
            if vocab and isinstance(next(iter(vocab.values())), dict):  # per-language vocab files
                vocab = next(iter(vocab.values()))
            self._id_to_token = {int(index): token for token, index in vocab.items()}
            self._blank_id = int(vocab.get("<pad>", 0))
            self._extractor = Wav2Vec2FeatureExtractor.from_pretrained(self.model_id)
            model = Wav2Vec2ForCTC.from_pretrained(self.model_id)
            model.eval()
            self._model = model

    def _infer(self, samples: np.ndarray, sample_rate: int) -> PhonemeRecognition:
        import torch

        self.load()
        inputs = self._extractor(samples, sampling_rate=sample_rate, return_tensors="pt")
        with torch.inference_mode():
            logits = self._model(inputs.input_values).logits[0].cpu().numpy()
        tokens, frame_confidence = ctc_greedy_decode(logits, self._id_to_token, self._blank_id, _SPECIAL)
        phonemes, confidences = to_reference_phonemes(tokens)
        overall = float(np.mean(confidences)) if confidences else frame_confidence
        return PhonemeRecognition(
            phonemes=phonemes, phoneme_confidences=confidences, confidence=overall, model=self.name
        )

    async def recognize(
        self, samples: np.ndarray, sample_rate: int, reference_phonemes: list[str]
    ) -> PhonemeRecognition:
        # Free recognition: the reference is NOT used, so the output reflects only what was heard.
        return await asyncio.to_thread(self._infer, samples, sample_rate)


@lru_cache
def get_recognizer() -> Wav2Vec2PhonemeRecognizer:
    return Wav2Vec2PhonemeRecognizer(settings.PHONEME_MODEL_ID)
