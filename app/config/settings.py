# app/config/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    OPENAI_API_KEY: str = Field(..., min_length=10)
    MODEL_NAME: str = "gpt-4o"
    MAX_TOKENS: int = 500
    ADMIN_SECRET: str = "changeme"
    CORS_ORIGINS: str = "*"

    RATE_LIMIT: int = 60
    RATE_WINDOW_SECONDS: int = 60

    OPENAI_MAX_CONCURRENCY: int = 5
    OPENAI_MAX_RETRIES: int = 3
    OPENAI_RETRY_BASE_DELAY: float = 0.5

    LOG_LEVEL: str = "INFO"

settings = Settings()
