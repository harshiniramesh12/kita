from src.pronunciation import feedback, ipa
from src.pronunciation.alignment import align
from src.pronunciation.assessment import Thresholds, assess
from src.pronunciation.recognizers import PhonemeRecognition

THRESHOLDS = Thresholds(min_confidence=0.7, min_phoneme_confidence=0.6, max_error_rate=0.5, ignore_diacritics=True)


def recognition(phonemes, confidence=0.9, phoneme_confidences="auto"):
    if phoneme_confidences == "auto":
        phoneme_confidences = [0.9] * len(phonemes)
    return PhonemeRecognition(list(phonemes), phoneme_confidences, confidence, "test")


def test_alignment_operations():
    ops = [pair.op for pair in align(list("lori"), list("loli"))]
    assert ops == ["match", "match", "substitution", "match"]
    ops = [pair.op for pair in align(list("lori"), list("loi"))]
    assert ops == ["match", "match", "deletion", "match"]
    pairs = align(["b", "u", "ŋ", "a"], ["b", "u", "ŋ", "g", "a"])
    assert [pair.op for pair in pairs] == ["match", "match", "match", "addition", "match"]
    assert pairs[3].reference_index == 3 and pairs[3].produced == "g"


def test_correct():
    result = assess(ipa.parse_transcription("[lo+ri]"), recognition("lori"), THRESHOLDS)
    assert result.result_status == "correct"
    assert result.errors == [] and result.error_type is None
    assert result.confidence == 0.9
    assert feedback.build(result).message == feedback.CORRECT


def test_unreleased_stop_matches_plain_stop_when_ignoring_diacritics():
    parsed = ipa.parse_transcription("[ta+kut̚]")
    assert assess(parsed, recognition("takut"), THRESHOLDS).result_status == "correct"
    strict = Thresholds(0.7, 0.6, 0.5, ignore_diacritics=False)
    assert assess(parsed, recognition("takut"), strict).result_status == "incorrect"


def test_substitution_of_target():
    result = assess(ipa.parse_transcription("[lo+ri]"), recognition("loli"), THRESHOLDS)
    assert result.result_status == "incorrect"
    assert result.error_type == "substitution"
    [error] = result.errors
    assert (error.expected, error.produced, error.segment_index) == ("r", "l", 2)
    assert (error.syllable_index, error.syllable, error.word_position, error.is_target) == (2, "ri", "medial", True)
    fb = feedback.build(result)
    assert fb.message == "Sebutan anda belum tepat. Cuba perhatikan penghasilan bunyi /r/ dalam perkataan ini."
    assert fb.details[0] == 'Pada suku kata ke-2 "ri", bunyi /r/ kedengaran seperti /l/.'
    assert fb.details[1] == feedback.TIPS["r"]


def test_deletion():
    result = assess(ipa.parse_transcription("[da+taŋ]"), recognition("data"), THRESHOLDS)
    assert result.error_type == "deletion"
    [error] = result.errors
    assert (error.expected, error.produced, error.word_position) == ("ŋ", None, "final")
    assert "tidak kedengaran" in feedback.build(result).details[0]


def test_addition():
    result = assess(ipa.parse_transcription("[bu+ŋa]"), recognition(["b", "u", "ŋ", "g", "a"]), THRESHOLDS)
    assert result.error_type == "addition"
    [error] = result.errors
    assert (error.expected, error.produced, error.syllable_index) == (None, "g", 2)
    assert "bunyi tambahan /g/" in feedback.build(result).details[0]


def test_errors_on_non_target_phonemes_are_detected():
    result = assess(ipa.parse_transcription("[ma+lah]"), recognition("mala"), THRESHOLDS)
    assert result.result_status == "incorrect"
    assert result.errors[0].is_target is False


def test_multiple_error_types():
    parsed = ipa.parse_transcription("[pər+bin+ca+ŋan]")
    detected = ["p", "ə", "l", "b", "i", "n", "c", "a", "n", "a", "n", "ə"]
    result = assess(parsed, recognition(detected), THRESHOLDS)
    assert result.error_type == "multiple"
    assert {error.error_type for error in result.errors} == {"substitution", "addition"}


def test_inconclusive_without_confidence():
    result = assess(ipa.parse_transcription("[lo+ri]"), recognition("lori", confidence=None), THRESHOLDS)
    assert result.result_status == "inconclusive"
    assert result.confidence is None
    assert feedback.build(result).message == feedback.INCONCLUSIVE


def test_inconclusive_low_overall_confidence():
    result = assess(ipa.parse_transcription("[lo+ri]"), recognition("lori", confidence=0.4), THRESHOLDS)
    assert result.result_status == "inconclusive"
    assert result.inconclusive_code == "low_confidence"
    assert result.confidence == 0.4


def test_inconclusive_low_phoneme_confidence_even_if_sequence_matches():
    rec = recognition("lori", phoneme_confidences=[0.9, 0.9, 0.3, 0.9])
    assert assess(ipa.parse_transcription("[lo+ri]"), rec, THRESHOLDS).result_status == "inconclusive"


def test_inconclusive_when_mostly_different_or_incomplete():
    assert assess(ipa.parse_transcription("[pu+ra+ta]"), recognition("pu"), THRESHOLDS).result_status == "inconclusive"
    assert assess(ipa.parse_transcription("[lo+ri]"), recognition(""), THRESHOLDS).result_status == "inconclusive"
