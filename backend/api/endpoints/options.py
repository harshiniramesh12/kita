from api.schemas import Choice, ModelChoice, OptionsResponse, ProviderError
from src.insights import catalog


async def get_options(refresh: bool = False) -> OptionsResponse:
    await catalog.refresh(force=refresh)
    return OptionsResponse(
        languages=[Choice(value=code, label=label) for code, label in catalog.languages().items()],
        speaker_types=[Choice(value=key, label=label) for key, label in catalog.speaker_types().items()],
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
