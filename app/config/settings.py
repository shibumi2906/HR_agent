# app/config/settings.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    OPENAI_API_KEY: str = Field(..., min_length=1)
    MODEL_NAME: str = "gpt-4o"
    MAX_TOKENS: int = 2000
    ADMIN_SECRET: str = "changeme"
    CORS_ORIGINS: str = "*"

    RATE_LIMIT: int = 60
    RATE_WINDOW_SECONDS: int = 60

    OPENAI_MAX_CONCURRENCY: int = Field(default=5, ge=1)
    OPENAI_MAX_RETRIES: int = Field(default=3, ge=1)
    OPENAI_RETRY_BASE_DELAY: float = Field(default=0.5, ge=0)

    LOG_LEVEL: str = "INFO"

settings = Settings()
