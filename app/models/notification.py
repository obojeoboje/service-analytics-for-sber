"""Notification configuration model."""

from datetime import datetime

from sqlalchemy import String, Integer, Float, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class NotificationConfig(Base):
    """Model for notification settings."""
    
    __tablename__ = "notification_configs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Threshold for triggering notifications (percentage of violations)
    threshold_percent: Mapped[float] = mapped_column(
        Float,
        default=10.0,
        nullable=False,
        comment="Violation percentage threshold to trigger notifications"
    )
    
    # Email settings
    email_recipients: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Comma-separated list of email recipients"
    )
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Webhook settings
    webhook_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    webhook_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    def __repr__(self) -> str:
        return f"<NotificationConfig(threshold={self.threshold_percent}%, active={self.is_active})>"
    
    def get_email_list(self) -> list[str]:
        """Parse email recipients into a list."""
        if not self.email_recipients:
            return []
        return [email.strip() for email in self.email_recipients.split(",") if email.strip()]
