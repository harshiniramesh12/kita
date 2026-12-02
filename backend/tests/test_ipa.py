import unicodedata

import pytest

from src.db.pronunciation_references import derived_fields
from src.pronunciation import ipa
from src.pronunciation.seed import build_seed_documents
from src.pronunciation.seed_data import DRAFT_SOURCE, INITIAL_REFERENCES


def test_syllable_boundaries_are_not_phonemes():
    parsed = ipa.parse_transcription("[pə+nə+ro+ka+an]")
    assert parsed.syllable_transcription == "[pə+nə+ro+ka+an]"
    assert parsed.ipa_transcription == "[pənərokaan]"
    assert parsed.syllable_count == 5
    assert parsed.syllables == ["pə", "nə", "ro", "ka", "an"]
    assert "+" not in parsed.phonemes
    assert parsed.phonemes == ["p", "ə", "n", "ə", "r", "o", "k", "a", "a", "n"]


@pytest.mark.parametrize(
    ("transcription", "phonemes"),
    [
        ("[raʔ+jat]", ["r", "a", "ʔ", "j", "a", "t"]),
        ("[ta+kut̚]", ["t", "a", "k", "u", "t̚"]),
        ("[pʰə+rap]", ["pʰ", "ə", "r", "a", "p"]),
        ("[tʃa+ri]", ["tʃ", "a", "r", "i"]),
        ("[ɲa+ɲi]", ["ɲ", "a", "ɲ", "i"]),
        ("[ax+bar]", ["a", "x", "b", "a", "r"]),
    ],
)
def test_ipa_symbols_are_preserved_as_segments(transcription, phonemes):
    parsed = ipa.parse_transcription(transcription)
    assert parsed.phonemes == phonemes
    # Nothing was dropped or ASCII-folded: re-joining gives back the original symbols.
    assert "".join(parsed.phonemes) == transcription.strip("[]").replace("+", "")


def test_input_is_nfc_normalised():
    decomposed = unicodedata.normalize("NFD", "[ta+kut̚]")
    assert ipa.parse_transcription(decomposed).ipa_transcription == unicodedata.normalize("NFC", "[takut̚]")


def test_target_positions():
    parsed = ipa.parse_transcription("[bər+suŋ+guh]")
    targets, positions = ipa.target_phoneme_positions(parsed)
    assert targets == ["r", "ŋ"]
    assert positions == [
        {"phoneme": "r", "grapheme": "r", "segment_index": 2, "syllable_index": 1, "syllable": "bər",
         "syllable_position": "coda", "word_position": "medial"},
        {"phoneme": "ŋ", "grapheme": "ng", "segment_index": 5, "syllable_index": 2, "syllable": "suŋ",
         "syllable_position": "coda", "word_position": "medial"},
    ]


def test_repeated_target_is_listed_once_with_every_position():
    targets, positions = ipa.target_phoneme_positions(ipa.parse_transcription("[ɲa+ɲi]"))
    assert targets == ["ɲ"]
    assert [(p["syllable_index"], p["word_position"], p["grapheme"]) for p in positions] == [
        (1, "initial", "ny"),
        (2, "medial", "ny"),
    ]


def test_word_without_targets():
    fields = derived_fields("[ma+lah]")
    assert fields["target_phonemes"] == []
    assert fields["phoneme_positions"] == []


@pytest.mark.parametrize("bad", ["[]", "[lo++ri]", "[lo+ri.]", "[lo ri]", "[ˈlo+ri]"])
def test_invalid_transcriptions_are_rejected(bad):
    with pytest.raises(ipa.TranscriptionError):
        ipa.parse_transcription(bad)


def test_seed_documents():
    docs = build_seed_documents()
    assert len(docs) == len(INITIAL_REFERENCES) == 60
    assert len({doc["word"] for doc in docs}) == 60
    for doc in docs:
        assert doc["language"] == "ms-MY"
        assert doc["pronunciation_standard"] == "standard_malay"
        assert doc["verification_status"] == "pending_review"
        assert doc["source"] == DRAFT_SOURCE
        assert doc["reference_audio_path"] is None
        assert doc["syllable_count"] == doc["syllable_transcription"].count("+") + 1
        assert set(doc["target_phonemes"]) <= {"r", "ɲ", "ŋ"}
    flagged = [doc["word"] for doc in docs if doc["requires_manual_review"]]
    assert flagged == ["kole"]
