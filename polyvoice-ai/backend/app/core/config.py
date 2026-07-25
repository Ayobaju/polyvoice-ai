"""
Centralized application configuration.
Loaded once as a singleton via functools.lru_cache so every module
shares the same validated settings object (12-factor style config).
"""
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "PolyVoice AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str

    ALLOWED_ORIGINS: str = "http://localhost:3000"

    WHISPER_MODEL_SIZE: str = "base"
    WHISPER_DEVICE: str = "cpu"
    WHISPER_COMPUTE_TYPE: str = "int8"

    TRANSLATION_PROVIDER: str = "google"
    NLLB_MODEL_NAME: str = "facebook/nllb-200-distilled-600M"

    STORAGE_ENDPOINT_URL: str = ""
    STORAGE_BUCKET: str = "polyvoice-audio"
    STORAGE_ACCESS_KEY: str = ""
    STORAGE_SECRET_KEY: str = ""
    STORAGE_REGION: str = "us-east-1"

    RATE_LIMIT: str = "60/minute"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> "Settings":
    return Settings()
