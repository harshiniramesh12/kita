from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # Resolve .env from the backend folder so the server works from any working directory.
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "BicaraKita API"
    API_PREFIX: str = "/api"

    # Server (server.py)
    SERVER_HOST: str = "127.0.0.1"
    SERVER_PORT: int = 8000
    SERVER_RELOAD: bool = True

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "kita-db"
    RECORDINGS_COLLECTION: str = "recordings"
    API_KEYS_COLLECTION: str = "api_keys"
    AUDIO_BUCKET: str = "audio"

    # Security: encrypts API keys stored in MongoDB (required, set in .env)
    SECRET_KEY: str

    # HTTP
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001"]
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024

    # Selector options
    SUPPORTED_LANGUAGES: dict[str, str] = {
        "ms": "Bahasa Melayu",
        "en": "English",
        "ta": "Tamil",
        "zh": "Mandarin",
    }
    SPEAKER_TYPES: dict[str, str] = {
        "native": "Native speaker",
        "non_native": "Non-native speaker",
    }

    # LLM providers (keys can also be saved from the Settings page)
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # Model discovery: models are listed from the providers, filtered, and (Gemini) probed.
    MODEL_CACHE_TTL_SECONDS: int = 21600
    MODEL_PROBE_TIMEOUT_SECONDS: float = 20

    # Analysis: retries for transient provider errors (503 high demand, 429 rate limit)
    ANALYSIS_MAX_RETRIES: int = 2
    ANALYSIS_RETRY_BASE_SECONDS: float = 2
    GEMINI_MODEL_PREFIX: str = "gemini-"
    GEMINI_MODEL_EXCLUDE: list[str] = [
        "tts", "image", "embedding", "live", "native-audio", "transcribe",
        "robotics", "computer-use", "customtools", "banana",
    ]
    OPENAI_MODEL_PREFIX: str = "gpt-"
    OPENAI_AUDIO_MODEL_EXCLUDE: list[str] = ["realtime", "tts", "transcribe"]
    OPENAI_TEXT_MODEL_EXCLUDE: list[str] = [
        "audio", "realtime", "tts", "transcribe", "image", "search", "instruct", "codex",
    ]

    # Whisper + text LLM pipeline
    WHISPER_MODEL_SIZE: str = "small"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"

    # Audio conversion target for engines that need WAV
    WAV_SAMPLE_RATE: int = 16000


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
