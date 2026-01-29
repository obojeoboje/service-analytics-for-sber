"""API endpoints for notification settings."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.notification import NotificationConfig
from app.schemas.notification import (
    NotificationConfigCreate,
    NotificationConfigUpdate,
    NotificationConfigResponse
)
from app.services.notifier import Notifier, NotificationResult

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/notifications", response_model=NotificationConfigResponse)
async def get_notification_settings(
    session: AsyncSession = Depends(get_session)
):
    """Get current notification settings."""
    result = await session.execute(
        select(NotificationConfig).where(NotificationConfig.is_active == True).limit(1)
    )
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=404,
            detail="No notification configuration found. Create one first."
        )
    
    return config


@router.post("/notifications", response_model=NotificationConfigResponse, status_code=201)
async def create_notification_settings(
    config_data: NotificationConfigCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create notification settings."""
    # Deactivate existing configs
    result = await session.execute(
        select(NotificationConfig).where(NotificationConfig.is_active == True)
    )
    existing_configs = result.scalars().all()
    for existing in existing_configs:
        existing.is_active = False
    
    config = NotificationConfig(
        threshold_percent=config_data.threshold_percent,
        email_recipients=config_data.email_recipients,
        email_enabled=config_data.email_enabled,
        webhook_url=config_data.webhook_url,
        webhook_enabled=config_data.webhook_enabled,
        is_active=True
    )
    
    session.add(config)
    await session.commit()
    await session.refresh(config)
    
    return config


@router.put("/notifications", response_model=NotificationConfigResponse)
async def update_notification_settings(
    config_data: NotificationConfigUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update notification settings."""
    result = await session.execute(
        select(NotificationConfig).where(NotificationConfig.is_active == True).limit(1)
    )
    config = result.scalar_one_or_none()
    
    if not config:
        raise HTTPException(
            status_code=404,
            detail="No notification configuration found. Create one first."
        )
    
    # Update fields
    update_data = config_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)
    
    await session.commit()
    await session.refresh(config)
    
    return config


class TestNotificationRequest(BaseModel):
    """Request body for test notification."""
    webhook_url: Optional[str] = None
    email_recipients: Optional[str] = None


class TestNotificationResponse(BaseModel):
    """Response for test notification."""
    results: list[dict]
    success: bool
    message: str


@router.post("/notifications/test", response_model=TestNotificationResponse)
async def test_notification(
    request: TestNotificationRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    Send a test notification.
    
    Use provided webhook_url/email_recipients or fall back to saved configuration.
    """
    # Get config
    result = await session.execute(
        select(NotificationConfig).where(NotificationConfig.is_active == True).limit(1)
    )
    config = result.scalar_one_or_none()
    
    # Determine what to test
    webhook_url = request.webhook_url or (config.webhook_url if config else None)
    email_recipients = request.email_recipients or (config.email_recipients if config else None)
    
    if not webhook_url and not email_recipients:
        raise HTTPException(
            status_code=400,
            detail="No webhook URL or email recipients provided or configured"
        )
    
    notifier = Notifier(config)
    results = await notifier.send_test_notification(
        webhook_url=webhook_url,
        email_recipients=email_recipients if config and config.email_enabled else None
    )
    
    # Format results
    result_dicts = [
        {
            "channel": r.channel,
            "success": r.success,
            "message": r.message if r.success else r.error
        }
        for r in results
    ]
    
    all_success = all(r.success for r in results)
    
    return TestNotificationResponse(
        results=result_dicts,
        success=all_success,
        message="All notifications sent successfully" if all_success else "Some notifications failed"
    )
