"""BicaraKita FastAPI application: lifespan, middleware, routers."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import api_router
from src.config import settings
from src.db import api_keys
from src.db import client as mongo
from src.insights import catalog


@asynccontextmanager
async def lifespan(_: FastAPI):
    await mongo.connect()
    await api_keys.load()
    # Warm the model catalog in the background; requests that need it wait on its lock.
    warmup = asyncio.create_task(catalog.refresh())
    yield
    warmup.cancel()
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
