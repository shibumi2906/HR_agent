from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OPENAI_API_KEY: str = ""
    MODEL_NAME: str = "gpt-4o"
    MAX_TOKENS: int = 500
    ADMIN_SECRET: str = "changeme"
    CORS_ORIGINS: str = "*"  # comma-separated list or "*"

    # Rate limiting per partner (Authorization token)
    RATE_LIMIT: int = 60  # requests per window
    RATE_WINDOW_SECONDS: int = 60  # window size in seconds

    # OpenAI concurrency and retries
    OPENAI_MAX_CONCURRENCY: int = 5
    OPENAI_MAX_RETRIES: int = 3
    OPENAI_RETRY_BASE_DELAY: float = 0.5  # seconds

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"

settings = Settings()
