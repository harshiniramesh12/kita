from typing import Literal

from pydantic import BaseModel, Field


class ApiKeyStatus(BaseModel):
    provider: str
    label: str
    configured: bool
    source: Literal["database", "env"] | None
    hint: str | None


class ApiKeyUpdate(BaseModel):
    api_key: str = Field(min_length=8, max_length=512)
