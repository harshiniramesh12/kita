"""BicaraKita FastAPI application: lifespan, middleware, routers."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import api_router
from src.config import settings
from src.db import api_keys, pronunciation_attempts, pronunciation_references
from src.db import client as mongo
from src.insights import catalog
from src.pronunciation import recognizers


async def _warm_phoneme_model() -> None:
    try:
        recognizer = recognizers.get_recognizer()
    except recognizers.RecognizerNotConfigured:
        return
    load = getattr(recognizer, "load", None)
    if load is not None:
        try:
            await asyncio.to_thread(load)
        except Exception:
            logging.getLogger(__name__).exception("Could not load the phoneme model")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await mongo.connect()
    await pronunciation_references.ensure_indexes()
    await pronunciation_attempts.ensure_indexes()
    await api_keys.load()
    # Warm the model catalog in the background; requests that need it wait on its lock.
    warmup = asyncio.create_task(catalog.refresh())
    phoneme_warmup = asyncio.create_task(_warm_phoneme_model())
    yield
    warmup.cancel()
    phoneme_warmup.cancel()
    await mongo.close()


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Speech pronunciation and grammar insights",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    return {"status": "healthy", "database": "up" if await mongo.ping() else "down"}
