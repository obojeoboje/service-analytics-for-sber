"""Pydantic schemas for Notification Config API."""

from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class NotificationConfigBase(BaseModel):
    """Base schema for notification config."""
    threshold_percent: float = Field(
        default=10.0,
        ge=0,
        le=100,
        description="Violation percentage threshold (0-100)"
    )
    email_recipients: str | None = Field(
        None,
        description="Comma-separated list of email addresses"
    )
    email_enabled: bool = False
    webhook_url: str | None = Field(None, max_length=1000)
    webhook_enabled: bool = True


class NotificationConfigCreate(NotificationConfigBase):
    """Schema for creating notification config."""
    pass


class NotificationConfigUpdate(BaseModel):
    """Schema for updating notification config."""
    threshold_percent: float | None = Field(None, ge=0, le=100)
    email_recipients: str | None = None
    email_enabled: bool | None = None
    webhook_url: str | None = Field(None, max_length=1000)
    webhook_enabled: bool | None = None
    is_active: bool | None = None


class NotificationConfigResponse(NotificationConfigBase):
    """Schema for notification config response."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}
