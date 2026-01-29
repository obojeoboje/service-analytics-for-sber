"""Pydantic schemas for SLA Violation API."""

from datetime import datetime
from pydantic import BaseModel

from app.models.violation import ViolationType
from app.schemas.ticket import TicketResponse


class ViolationBase(BaseModel):
    """Base schema for violation data."""
    ticket_id: int
    violation_type: ViolationType
    expected_time: datetime
    actual_time: datetime
    exceeded_by_seconds: float


class ViolationResponse(ViolationBase):
    """Schema for violation response."""
    id: int
    detected_at: datetime
    exceeded_by_hours: float
    
    model_config = {"from_attributes": True}


class ViolationWithTicket(ViolationResponse):
    """Schema for violation with ticket details."""
    ticket: TicketResponse
