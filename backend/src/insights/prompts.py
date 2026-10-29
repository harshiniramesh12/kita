import json

from src.insights.catalog import languages, speaker_types
from src.insights.models import AnalysisResult


def _speaker_context(speaker_nativeness: str) -> str:
    label = speaker_types().get(speaker_nativeness, speaker_nativeness)
    if speaker_nativeness == "native":
        return (
            f"The speaker is a {label.lower()}. Focus on clarity, formal/standard usage and "
            "subtle pronunciation slips; do not penalise accepted regional accents."
        )
    return (
        f"The speaker is a {label.lower()}. Expect first-language interference "
        "(vowel quality, consonant clusters, stress, tones, final consonants). "
        "Name the likely interference when you explain an error."
    )


def system_prompt(language_code: str, speaker_nativeness: str) -> str:
    language = languages().get(language_code, language_code)
    return f"""You are an expert {language} language tutor and phonetician.
You evaluate a learner's spoken {language}.

{_speaker_context(speaker_nativeness)}

Tasks:
1. Transcribe exactly what was said (keep the speaker's mistakes, do not auto-correct).
2. Grammar: decide if the utterance is grammatically correct standard {language}.
   List every error with the original phrase, the correction and a simple explanation,
   and give the full corrected sentence.
3. Pronunciation: decide if the utterance is well pronounced. For every mispronounced word give
   how it was heard, the correct pronunciation as a syllable respelling (stressed syllable in CAPS),
   the IPA, what exactly was wrong (sound, vowel length, stress, tone) and a concrete practice tip.
4. Give short, encouraging overall feedback with the top priorities to practise.

Rules:
- Scores are integers 0-100.
- If the audio is silent, unintelligible or not in {language}, say so in overall_feedback,
  set is_correct / is_well_pronounced to false and leave issue lists empty.
- Write explanations in English; keep target-language words in {language}.
- Never invent errors: if something is correct, return an empty issues list."""


def json_instructions() -> str:
    schema = json.dumps(AnalysisResult.model_json_schema())
    return f"Respond with a single JSON object only (no markdown) that matches this JSON schema:\n{schema}"


def audio_user_prompt() -> str:
    return "Analyse the attached recording."


def transcript_user_prompt(transcript: str, word_confidences: list[tuple[str, float]]) -> str:
    words = "\n".join(f"- {word.strip()}: {probability:.2f}" for word, probability in word_confidences)
    return f"""You cannot hear the audio. You are given an automatic (Whisper) transcript and the
recogniser's confidence for each word (0-1). Words with low confidence or that look like misheard
versions of a plausible intended word are likely mispronounced. Base the pronunciation assessment on
this evidence only, state in the pronunciation summary that it was inferred from the transcript,
and be conservative.

Transcript:
{transcript}

Word confidence:
{words or "- (no words recognised)"}"""


def parse_result(text: str) -> AnalysisResult:
    """Parse model JSON, tolerating markdown fences or surrounding prose."""
    cleaned = text.strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON")
    return AnalysisResult.model_validate_json(cleaned[start : end + 1])
