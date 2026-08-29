from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # core
    DB_URL: str
    PROJECT_NAME: str = "CV Tailor"
    PROJECT_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    UPLOAD_DIR: Path = Path("media")

    # authentication
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOUR: int = 24
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30

    # redis
    REDIS_URL: str

    # frontend integration
    FRONTEND_ORIGINS: List[str] = ["http://localhost:5173"]
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    COOKIE_DOMAIN: str | None = None
    APP_TIMEZONE: str = "UTC"

    # LLM providers
    CLAUDE_MODEL: str = "claude-opus-5"
    OPENAI_MODEL: str = "gpt-4o"
    ANTHROPIC_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    LLM_SESSION_TTL_MINUTES: int = 120
    LLM_REQUEST_TIMEOUT_SECONDS: int = 120

    # cover letter
    DEFAULT_COVER_LETTER_WORD_LIMIT: int = 450

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
