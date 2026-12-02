from api.schemas import Choice, ModelChoice, OptionsResponse, ProviderError
from src.config import settings
from src.insights import catalog


async def get_options(refresh: bool = False) -> OptionsResponse:
    await catalog.refresh(force=refresh)
    return OptionsResponse(
        pronunciation_language=Choice(
            value=settings.PRONUNCIATION_LANGUAGE, label=settings.PRONUNCIATION_LANGUAGE_NAME
        ),
        feedback_languages=[Choice(value=code, label=label) for code, label in settings.FEEDBACK_LANGUAGES.items()],
        models=[
            ModelChoice(
                id=option.id,
                label=option.label,
                engine=option.engine,
                assesses_audio=option.assesses_audio,
                available=option.available,
            )
            for option in catalog.list_models()
        ],
        provider_errors=[
            ProviderError(provider=provider, message=message) for provider, message in catalog.errors().items()
        ],
    )
