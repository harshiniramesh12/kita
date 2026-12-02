"""Malay learner feedback for an assessment."""

from dataclasses import dataclass

from src.pronunciation import ipa
from src.pronunciation.assessment import Assessment, PhonemeError

CORRECT = "Sebutan anda betul! Teruskan usaha untuk mengekalkan sebutan yang tepat."
INCONCLUSIVE = "Sebutan anda belum dapat dinilai dengan jelas. Sila rakam semula perkataan tersebut."

TIPS: dict[str, str] = {
    "r": (
        "Bunyi /r/: getarkan atau ketukkan hujung lidah pada gusi di belakang gigi atas. "
        "Jangan gantikan dengan /l/ atau bunyi dari kerongkong."
    ),
    "ɲ": (
        "Bunyi /ɲ/ (ny): tekan bahagian tengah lidah pada lelangit keras dan sebut sebagai satu "
        "bunyi sengau, bukan /n/ diikuti /j/."
    ),
    "ŋ": (
        "Bunyi /ŋ/ (ng): naikkan bahagian belakang lidah ke lelangit lembut dan biarkan udara keluar "
        "melalui hidung. Jangan gantikan dengan /n/ dan jangan tambah bunyi /g/."
    ),
}


@dataclass(frozen=True)
class Feedback:
    message: str
    details: list[str]


def _detail(error: PhonemeError) -> str:
    where = f'suku kata ke-{error.syllable_index} "{error.syllable}"'
    if error.error_type == "substitution":
        return f"Pada {where}, bunyi /{error.expected}/ kedengaran seperti /{error.produced}/."
    if error.error_type == "deletion":
        return f"Pada {where}, bunyi /{error.expected}/ tidak kedengaran."
    return f"Terdapat bunyi tambahan /{error.produced}/ berhampiran {where}."


def _focus_sounds(errors: list[PhonemeError]) -> list[str]:
    """Sounds to name in the headline: target phonemes first, then the rest."""
    sounds: list[str] = []
    ordered = sorted(errors, key=lambda error: not error.is_target)
    for error in ordered:
        sound = error.expected or error.produced
        if sound and sound not in sounds:
            sounds.append(sound)
    return sounds


def build(assessment: Assessment) -> Feedback:
    if assessment.result_status == "correct":
        return Feedback(CORRECT, [])
    if assessment.result_status == "inconclusive":
        return Feedback(INCONCLUSIVE, [])

    sounds = ", ".join(f"/{sound}/" for sound in _focus_sounds(assessment.errors))
    message = f"Sebutan anda belum tepat. Cuba perhatikan penghasilan bunyi {sounds} dalam perkataan ini."
    details = [_detail(error) for error in assessment.errors]
    tips_added: set[str] = set()
    for error in assessment.errors:
        for symbol in (error.expected, error.produced):
            base = ipa.base_symbol(symbol) if symbol else None
            if base in TIPS and base not in tips_added:
                tips_added.add(base)
                details.append(TIPS[base])
    return Feedback(message, details)
