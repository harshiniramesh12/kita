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

    # Pronunciation is always assessed in Bahasa Melayu; it is not user-selectable.
    PRONUNCIATION_LANGUAGE: str = "ms"
    PRONUNCIATION_LANGUAGE_NAME: str = "Bahasa Melayu"
    # Languages the learner-facing feedback can be written in (the interface language).
    FEEDBACK_LANGUAGES: dict[str, str] = {"ms": "Bahasa Melayu", "en": "English"}
    DEFAULT_FEEDBACK_LANGUAGE: str = "ms"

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

    # Pronunciation references (MongoDB collections)
    PRONUNCIATION_REFERENCES_COLLECTION: str = "pronunciation_references"
    PRONUNCIATION_REFERENCE_AUDIO_COLLECTION: str = "pronunciation_reference_audio"
    PRONUNCIATION_ATTEMPTS_COLLECTION: str = "pronunciation_attempts"

    # Phoneme-level verification. Empty PHONEME_RECOGNIZER = none installed: /verify returns 503.
    PHONEME_RECOGNIZER: str = ""
    PHONEME_SAMPLE_RATE: int = 16000
    # Used when PHONEME_RECOGNIZER=wav2vec2-espeak (downloaded from Hugging Face on first use).
    PHONEME_MODEL_ID: str = "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
    PHONEME_TORCH_THREADS: int = 0  # 0 = PyTorch default
    # Only references with verification_status "verified" (and no manual-review flag) are assessable.
    PRONUNCIATION_REQUIRE_VERIFIED_REFERENCE: bool = True
    PRONUNCIATION_MIN_CONFIDENCE: float = 0.7
    PRONUNCIATION_MIN_PHONEME_CONFIDENCE: float = 0.6
    PRONUNCIATION_MAX_ERROR_RATE: float = 0.5
    PRONUNCIATION_IGNORE_DIACRITICS: bool = True
    # Recording quality gates (before the recognizer runs) -> inconclusive
    PRONUNCIATION_MIN_AUDIO_SECONDS: float = 0.3
    PRONUNCIATION_MIN_RMS: float = 0.003  # float32 RMS in [-1, 1]; below this the clip is treated as silent


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
