"""AGENTWATCH: Central configuration using pydantic-settings.

All env vars are validated on startup. Missing required vars crash immediately.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Centralized configuration with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str
    database_url_sync: str

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_stream_name: str = "agentwatch:events"
    redis_consumer_group: str = "agentwatch-core"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_secret_key: str
    cors_origins: List[str] = ["http://localhost:5173"]

    # OTel
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "agentwatch"

    # Behavior
    enable_auto_pause_on_budget_exceeded: bool = True
    enable_auto_kill_on_loop_detected: bool = False
    heartbeat_timeout_seconds: int = 90
    loop_detection_window_size: int = 20
    loop_detection_threshold: float = 0.7

    # Alerts
    alert_webhook_url: str | None = None
    log_level: str = "INFO"

    @field_validator("loop_detection_threshold")
    @classmethod
    def validate_threshold(cls, v: float) -> float:
        """Ensure threshold is between 0 and 1."""
        if not 0.0 < v <= 1.0:
            raise ValueError("loop_detection_threshold must be between 0 and 1")
        return v


settings = Settings()  # type: ignore[call-arg]
