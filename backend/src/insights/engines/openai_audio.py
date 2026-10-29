import base64

from src.insights import prompts
from src.insights.audio import to_wav
from src.insights.clients import openai as client
from src.insights.models import AnalysisResult


async def analyze_audio(
    model: str, audio: bytes, content_type: str, language: str, speaker_nativeness: str
) -> AnalysisResult:
    # OpenAI audio input accepts only wav/mp3; always normalise to WAV.
    wav = to_wav(audio)
    response = await client().chat.completions.create(
        model=model,
        modalities=["text"],
        messages=[
            {
                "role": "system",
                "content": f"{prompts.system_prompt(language, speaker_nativeness)}\n\n{prompts.json_instructions()}",
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompts.audio_user_prompt()},
                    {
                        "type": "input_audio",
                        "input_audio": {"data": base64.b64encode(wav).decode("ascii"), "format": "wav"},
                    },
                ],
            },
        ],
    )
    return prompts.parse_result(response.choices[0].message.content or "")


async def analyze_text(model: str, user_prompt: str, language: str, speaker_nativeness: str) -> AnalysisResult:
    response = await client().chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": f"{prompts.system_prompt(language, speaker_nativeness)}\n\n{prompts.json_instructions()}",
            },
            {"role": "user", "content": user_prompt},
        ],
    )
    return prompts.parse_result(response.choices[0].message.content or "")
