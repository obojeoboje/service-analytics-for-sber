"""Pydantic schemas for SLA Rule API."""

from pydantic import BaseModel, Field

from app.models.ticket import TicketPriority


class SLARuleBase(BaseModel):
    """Base schema for SLA rule data."""
    response_time_hours: float = Field(..., gt=0, description="Maximum response time in hours")
    resolution_time_hours: float = Field(..., gt=0, description="Maximum resolution time in hours")
    description: str | None = Field(None, max_length=500)


class SLARuleCreate(SLARuleBase):
    """Schema for creating an SLA rule."""
    priority: TicketPriority


class SLARuleUpdate(BaseModel):
    """Schema for updating an SLA rule."""
    response_time_hours: float | None = Field(None, gt=0)
    resolution_time_hours: float | None = Field(None, gt=0)
    description: str | None = Field(None, max_length=500)
    is_active: bool | None = None


class SLARuleResponse(SLARuleBase):
    """Schema for SLA rule response."""
    id: int
    priority: TicketPriority
    is_active: bool
    
    model_config = {"from_attributes": True}
