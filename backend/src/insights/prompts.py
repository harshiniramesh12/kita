import json

from src.config import settings
from src.insights.models import AnalysisResult


def _target_context(target_word: str | None) -> str:
    if not target_word:
        return "The learner did not specify a target word; assess whatever Malay they said."
    return (
        f'The learner was practising the Malay word "{target_word}". Compare what you hear with the '
        "standard Malay pronunciation of that word."
    )


def system_prompt(feedback_language: str, target_word: str | None = None) -> str:
    """Pronunciation is always assessed in Bahasa Melayu; only the feedback language varies."""
    language = settings.PRONUNCIATION_LANGUAGE_NAME
    feedback = settings.FEEDBACK_LANGUAGES.get(feedback_language, settings.FEEDBACK_LANGUAGES["en"])
    return f"""You are an expert {language} language tutor and phonetician.
You evaluate a learner's spoken {language} (standard Malay, ms-MY).

{_target_context(target_word)}

Tasks:
1. Transcribe exactly what was said (keep the speaker's mistakes, do not auto-correct).
2. Grammar: decide if the utterance is grammatically correct standard {language}.
   List every error with the original phrase, the correction and a simple explanation,
   and give the full corrected sentence.
3. Pronunciation: decide if the utterance is well pronounced. For every mispronounced word give
   how it was heard, the correct pronunciation as a syllable respelling (stressed syllable in CAPS),
   the IPA, what exactly was wrong (which sound was substituted, deleted or added, vowel length,
   stress) and a concrete practice tip.
4. Give short, encouraging overall feedback with the top priorities to practise.

Rules:
- Scores are integers 0-100.
- If the audio is silent, unintelligible or not in {language}, say so in overall_feedback,
  set is_correct / is_well_pronounced to false and leave issue lists empty.
- Do not assume anything about the speaker's background, ethnicity or first language.
- Write every explanation, tip, summary and the overall feedback in {feedback}.
  Keep Malay words, respellings and IPA exactly as they are; never translate the Malay words.
- Never invent errors: if something is correct, return an empty issues list."""


def json_instructions() -> str:
    schema = json.dumps(AnalysisResult.model_json_schema())
    return f"Respond with a single JSON object only (no markdown) that matches this JSON schema:\n{schema}"


def audio_user_prompt() -> str:
    return "Analyse the attached recording."


def parse_result(text: str) -> AnalysisResult:
    """Parse model JSON, tolerating markdown fences or surrounding prose."""
    cleaned = text.strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON")
    return AnalysisResult.model_validate_json(cleaned[start : end + 1])
