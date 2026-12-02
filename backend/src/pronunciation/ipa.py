"""Parse syllabified IPA transcriptions such as "[pə+nə+ro+ka+an]".

The "+" marks syllable boundaries only; it is never a phoneme. IPA symbols are kept
exactly as written (NFC-normalised), including diacritics such as the unreleased-stop
mark in "t̚" and the aspiration mark in "pʰ".
"""

import unicodedata
from dataclasses import dataclass, field
from typing import Literal

SYLLABLE_SEPARATOR = "+"

# Base vowel symbols used to locate the syllable nucleus.
VOWELS = frozenset("aeiouəɛɔɪʊɐæɑɒʌɨʉɯøœy")

# Two-symbol affricates written without a tie bar are one segment.
_AFFRICATES = frozenset({("t", "ʃ"), ("d", "ʒ")})
_TIE_BARS = frozenset({"͡", "͜"})
_STRESS_MARKS = frozenset({"ˈ", "ˌ"})
_BRACKETS = (("[", "]"), ("/", "/"))


@dataclass(frozen=True)
class TargetPhoneme:
    symbol: str
    grapheme: str
    description: str


# Current research focus. Extend this mapping to track more phonemes; the stored
# reference keeps the full phoneme sequence, so errors on any phoneme are detected.
TARGET_PHONEMES: dict[str, TargetPhoneme] = {
    "r": TargetPhoneme("r", "r", "Malay rhotic consonant"),
    "ɲ": TargetPhoneme("ɲ", "ny", "palatal nasal consonant"),
    "ŋ": TargetPhoneme("ŋ", "ng", "velar nasal consonant"),
}

SyllablePosition = Literal["onset", "nucleus", "coda"]
WordPosition = Literal["initial", "medial", "final"]


class TranscriptionError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedTranscription:
    syllable_transcription: str  # "[lo+ri]" - as supplied, with syllable boundaries
    ipa_transcription: str  # "[lori]" - same symbols, without syllable boundaries
    syllable_phonemes: list[list[str]] = field(default_factory=list)

    @property
    def syllables(self) -> list[str]:
        return ["".join(segments) for segments in self.syllable_phonemes]

    @property
    def phonemes(self) -> list[str]:
        return [segment for segments in self.syllable_phonemes for segment in segments]

    @property
    def syllable_count(self) -> int:
        return len(self.syllable_phonemes)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).strip()


def base_symbol(segment: str) -> str:
    """Segment without diacritics/modifier letters, e.g. "t̚" -> "t", "pʰ" -> "p", "tʃ" -> "tʃ"."""
    return "".join(ch for ch in segment if not _is_modifier(ch) and ch not in _TIE_BARS)


def _is_modifier(ch: str) -> bool:
    return unicodedata.combining(ch) != 0 or unicodedata.category(ch) == "Lm"


def _strip_brackets(text: str) -> tuple[str, str, str]:
    for opening, closing in _BRACKETS:
        if len(text) >= 2 and text.startswith(opening) and text.endswith(closing):
            return opening, text[1:-1], closing
    return "", text, ""


def tokenize(syllable: str) -> list[str]:
    """Split one syllable into IPA segments; diacritics stay attached to their base symbol."""
    segments: list[str] = []
    for ch in syllable:
        if ch.isspace():
            raise TranscriptionError("Whitespace is not allowed inside a transcription")
        if ch in _STRESS_MARKS:
            raise TranscriptionError("Stress marks are not supported in reference transcriptions")
        if ch == SYLLABLE_SEPARATOR:
            raise TranscriptionError("'+' is a syllable boundary, not a phoneme")
        if segments and (_is_modifier(ch) or segments[-1][-1] in _TIE_BARS or ch in _TIE_BARS):
            segments[-1] += ch
        elif segments and (segments[-1], ch) in _AFFRICATES:
            segments[-1] += ch
        elif unicodedata.category(ch).startswith("L"):
            segments.append(ch)
        else:
            raise TranscriptionError(f"Unexpected character {ch!r} (U+{ord(ch):04X}) in transcription")
    return segments


def parse_transcription(raw: str) -> ParsedTranscription:
    text = normalize(raw)
    opening, inner, closing = _strip_brackets(text)
    if not inner:
        raise TranscriptionError("Transcription is empty")
    syllables = inner.split(SYLLABLE_SEPARATOR)
    if any(not syllable for syllable in syllables):
        raise TranscriptionError(f"Empty syllable in {raw!r}")
    syllable_phonemes = [tokenize(syllable) for syllable in syllables]
    return ParsedTranscription(
        syllable_transcription=text,
        ipa_transcription=f"{opening}{''.join(syllables)}{closing}",
        syllable_phonemes=syllable_phonemes,
    )


def is_vowel(segment: str) -> bool:
    return bool(segment) and segment[0] in VOWELS


def syllable_position(segments: list[str], index: int) -> SyllablePosition:
    vowel_indices = [i for i, segment in enumerate(segments) if is_vowel(segment)]
    if not vowel_indices or vowel_indices[0] <= index <= vowel_indices[-1]:
        return "nucleus"
    return "onset" if index < vowel_indices[0] else "coda"


def word_position(index: int, length: int) -> WordPosition:
    if index <= 0:
        return "initial"
    return "final" if index >= length - 1 else "medial"


def locate(parsed: ParsedTranscription, segment_index: int) -> dict:
    """Where a phoneme sits: syllable (1-based), position in syllable and in the word."""
    offset = 0
    for syllable_number, segments in enumerate(parsed.syllable_phonemes, start=1):
        if segment_index < offset + len(segments):
            local = segment_index - offset
            return {
                "segment_index": segment_index,
                "syllable_index": syllable_number,
                "syllable": "".join(segments),
                "syllable_position": syllable_position(segments, local),
                "word_position": word_position(segment_index, len(parsed.phonemes)),
            }
        offset += len(segments)
    raise IndexError(segment_index)


def target_phoneme_positions(
    parsed: ParsedTranscription, targets: dict[str, TargetPhoneme] = TARGET_PHONEMES
) -> tuple[list[str], list[dict]]:
    """Target phonemes present (in order of first appearance) and every occurrence's position."""
    found: list[str] = []
    positions: list[dict] = []
    for index, segment in enumerate(parsed.phonemes):
        target = targets.get(base_symbol(segment))
        if target is None:
            continue
        if target.symbol not in found:
            found.append(target.symbol)
        positions.append({"phoneme": target.symbol, "grapheme": target.grapheme, **locate(parsed, index)})
    return found, positions
