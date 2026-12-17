"""App configuration: loads API keys and settings from .env."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # read from .env (field names match env vars, case-insensitive)
    anthropic_api_key: str
    claude_model: str = "claude-sonnet-5-5"
    max_output_tokens: int = 1024

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra="ignore",
    )

@lru_cache
def get_settings() -> Settings:
    """Load settings once and reuse them."""
    return Settings()