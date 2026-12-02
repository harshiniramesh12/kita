"""Turn a CTC phoneme model's output into reference-style IPA phonemes with confidences.

Pure numpy, so it can be tested without loading the model.
"""

from dataclasses import dataclass

import numpy as np

from src.pronunciation import ipa

# Marks that carry no phoneme identity for this comparison.
_DROP_CHARS = str.maketrans("", "", "ːˑˈˌ")

# The model writes IPA with eSpeak conventions. Map its symbols onto the reference symbol set.
# Allophones that are acceptable in standard Malay are merged (e.g. tapped [ɾ] is a normal Malay /r/,
# [ɛ]/[ɔ] are normal realisations of /e/ /o/, [ɪ]/[ʊ] of /i/ /u/ in closed syllables).
# Sounds that signal a real error are deliberately NOT merged: English [ɹ] or uvular [ʁ] for /r/,
# [n] for /ŋ/, [nj] for /ɲ/, and so on.
SYMBOL_MAP: dict[str, str] = {
    "ɡ": "g",
    "ɾ": "r",
    "ɛ": "e",
    "ɔ": "o",
    "ɪ": "i",
    "ʊ": "u",
    "ɐ": "a",
    "ɑ": "a",
    "ɜ": "ə",
    "ɚ": "ə",
}


@dataclass(frozen=True)
class DecodedToken:
    token: str
    confidence: float  # mean top-1 probability over the frames the token spans


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=-1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=-1, keepdims=True)


def ctc_greedy_decode(
    logits: np.ndarray, id_to_token: dict[int, str], blank_id: int, skip: set[str]
) -> tuple[list[DecodedToken], float]:
    """Greedy CTC decoding. Returns the tokens and the mean top-1 probability over all frames."""
    probs = softmax(logits.astype(np.float64))
    best = probs.argmax(axis=-1)
    top = probs.max(axis=-1)
    tokens: list[DecodedToken] = []
    frame = 0
    while frame < len(best):
        token_id = int(best[frame])
        end = frame
        while end + 1 < len(best) and int(best[end + 1]) == token_id:
            end += 1
        token = id_to_token.get(token_id, "")
        if token_id != blank_id and token and token not in skip:
            tokens.append(DecodedToken(token, float(top[frame : end + 1].mean())))
        frame = end + 1
    return tokens, float(top.mean()) if len(top) else 0.0


def to_reference_phonemes(tokens: list[DecodedToken]) -> tuple[list[str], list[float]]:
    """Split multi-symbol tokens (e.g. diphthong "aɪ") into segments and map them to the
    reference symbol set. Each segment keeps its token's confidence."""
    phonemes: list[str] = []
    confidences: list[float] = []
    for decoded in tokens:
        text = ipa.normalize(decoded.token).translate(_DROP_CHARS)
        if not text:
            continue
        try:
            segments = ipa.tokenize(text)
        except ipa.TranscriptionError:
            continue
        for segment in segments:
            base = ipa.base_symbol(segment)
            mapped = SYMBOL_MAP.get(base, base)
            phonemes.append(mapped)
            confidences.append(decoded.confidence)
    return phonemes, confidences
