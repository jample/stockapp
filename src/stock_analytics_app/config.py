"""Configuration management for the stock analytics application."""

from typing import Optional
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application settings
    app_name: str = Field(default="Stock Analytics App", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    debug: bool = Field(default=False, alias="DEBUG")
    environment: str = Field(default="development", alias="ENVIRONMENT")

    # Server settings
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    reload: bool = Field(default=True, alias="RELOAD")

    # MongoDB settings
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "stock_analytics"
    mongodb_collection_stocks: str = "stocks"
    mongodb_collection_analysis: str = "analysis"
    mongodb_collection_kpi: str = "kpi_analysis"
    mongodb_collection_sessions: str = "user_sessions"
    mongodb_collection_logs: str = "update_logs"

    # External API settings
    yahoo_finance_timeout: int = 30
    api_rate_limit_per_minute: int = 60

    # Scheduler settings
    scheduler_timezone: str = "US/Eastern"
    daily_update_hour: int = 18  # 6 PM EST
    daily_update_minute: int = 0

    # Caching settings
    cache_expiry_hours: int = 24
    redis_url: Optional[str] = None

    # Logging settings
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file: Optional[str] = None

    # Security settings
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8080"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    cors_allow_headers: list[str] = ["*"]

    model_config = ConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings instance."""
    return settings
