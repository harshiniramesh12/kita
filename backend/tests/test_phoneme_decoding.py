import numpy as np
import pytest

from src.config import settings
from src.pronunciation import recognizers
from src.pronunciation.phoneme_decoding import DecodedToken, ctc_greedy_decode, to_reference_phonemes
from src.pronunciation.recognizers import PhonemeRecognition

from tests.conftest import make_wav

VOCAB = {0: "<pad>", 1: "l", 2: "o", 3: "ɾ", 4: "i", 5: "|"}


def frames(*ids: int, strength: float = 8.0) -> np.ndarray:
    logits = np.zeros((len(ids), len(VOCAB)))
    for row, token_id in enumerate(ids):
        logits[row, token_id] = strength
    return logits


def test_ctc_collapses_repeats_and_drops_blanks():
    tokens, overall = ctc_greedy_decode(frames(0, 1, 1, 0, 2, 3, 3, 0, 4, 5), VOCAB, blank_id=0, skip={"|", "<pad>"})
    assert [t.token for t in tokens] == ["l", "o", "ɾ", "i"]
    assert all(0.99 < t.confidence <= 1.0 for t in tokens)
    assert 0.99 < overall <= 1.0


def test_ctc_repeated_token_separated_by_blank_is_two_tokens():
    tokens, _ = ctc_greedy_decode(frames(4, 0, 4), VOCAB, blank_id=0, skip=set())
    assert [t.token for t in tokens] == ["i", "i"]


def test_confidence_reflects_model_uncertainty():
    tokens, _ = ctc_greedy_decode(frames(1, strength=0.5), VOCAB, blank_id=0, skip=set())
    assert tokens[0].confidence < 0.5


def test_symbols_are_mapped_to_reference_set():
    tokens = [DecodedToken(token, 0.9) for token in ["l", "ɔ", "ɾ", "iː", "ɡ", "aɪ"]]
    phonemes, confidences = to_reference_phonemes(tokens)
    assert phonemes == ["l", "o", "r", "i", "g", "a", "i"]
    assert confidences == [0.9] * 7


def test_error_sounds_are_not_merged():
    # English [ɹ] for Malay /r/ and [n] for /ŋ/ must stay different so they count as errors.
    phonemes, _ = to_reference_phonemes([DecodedToken("ɹ", 0.9), DecodedToken("n", 0.9), DecodedToken("ŋ", 0.9)])
    assert phonemes == ["ɹ", "n", "ŋ"]


def test_affricate_stays_one_segment():
    phonemes, _ = to_reference_phonemes([DecodedToken("tʃ", 0.8)])
    assert phonemes == ["tʃ"]


def test_wav2vec2_is_registered(monkeypatch):
    monkeypatch.setattr(settings, "PHONEME_RECOGNIZER", "unknown-model")
    with pytest.raises(recognizers.RecognizerNotConfigured):
        recognizers.get_recognizer()
    assert "wav2vec2-espeak" in recognizers._registry


async def test_recognize_endpoint_reports_what_was_heard(client, recognizer, db):
    from src.pronunciation import seed

    await seed.seed()
    recognizer.recognition = PhonemeRecognition(["l", "o", "ɹ", "i"], [0.9, 0.9, 0.7, 0.9], 0.85, "fake")
    response = await client.post(
        "/api/pronunciation/recognize",
        data={"word": "lori"},
        files={"audio": ("a.wav", make_wav(), "audio/wav")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["phonemes"] == ["l", "o", "ɹ", "i"]
    assert body["reference_phonemes"] == ["l", "o", "r", "i"]
    assert body["reference_verification_status"] == "pending_review"
    assert body["quality_issue"] is None
    assert "result_status" not in body  # recognition only, no verdict


async def test_recognize_endpoint_skips_model_for_silence(client, recognizer, db):
    response = await client.post(
        "/api/pronunciation/recognize", files={"audio": ("a.wav", make_wav(amplitude=0.0), "audio/wav")}
    )
    body = response.json()
    assert body["quality_issue"] == "silent" and body["phonemes"] == [] and recognizer.calls == 0
