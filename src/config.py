"""Configuration management using Pydantic Settings."""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # Confluence Cloud API
    confluence_email: str
    confluence_token: str
    confluence_base_url: str

    # Export Configuration
    export_dir: Path = Path("./exports")

    # Tree Configuration
    max_children_limit: int = 100  # Safety limit per page level
    pagination_limit: int = 50  # Items per Confluence API call

    # Export Timeout (seconds)
    export_timeout_seconds: int = 3600  # 1 hour default

    # Retry Configuration
    retry_max_attempts: int = 3
    retry_backoff_factor: float = 2.0

    # Logging Configuration
    log_file: Path = Path("./confluence-poc.log")
    log_level: str = "INFO"

    # FastAPI Server
    host: str = "127.0.0.1"
    port: int = 8000

    class Config:
        """Pydantic config."""

        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


settings = get_settings()
