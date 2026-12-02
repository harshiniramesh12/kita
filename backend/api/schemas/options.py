from pydantic import BaseModel


class Choice(BaseModel):
    value: str
    label: str


class ModelChoice(BaseModel):
    id: str
    label: str
    engine: str
    assesses_audio: bool
    available: bool


class ProviderError(BaseModel):
    provider: str
    message: str


class OptionsResponse(BaseModel):
    pronunciation_language: Choice  # fixed: Bahasa Melayu
    feedback_languages: list[Choice]
    models: list[ModelChoice]
    provider_errors: list[ProviderError]
