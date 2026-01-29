"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""
    
    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./sla_analytics.db",
        description="Database connection URL"
    )
    
    # SMTP Settings
    smtp_host: str = Field(default="smtp.example.com")
    smtp_port: int = Field(default=587)
    smtp_user: str = Field(default="")
    smtp_password: str = Field(default="")
    smtp_from: str = Field(default="sla-alerts@example.com")
    smtp_use_tls: bool = Field(default=True)
    
    # Webhook Settings
    webhook_url: str = Field(default="")
    
    # Notification Settings
    notification_threshold_percent: float = Field(
        default=10.0,
        description="Threshold percentage for SLA violations to trigger notifications"
    )
    
    # Scheduler Settings
    daily_report_hour: int = Field(default=9, ge=0, le=23)
    daily_report_minute: int = Field(default=0, ge=0, le=59)
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }


settings = Settings()
