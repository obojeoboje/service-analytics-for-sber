"""Pydantic schemas for Ticket API."""

from datetime import datetime
from pydantic import BaseModel, Field

from app.models.ticket import TicketPriority, TicketStatus


class TicketBase(BaseModel):
    """Base schema for ticket data."""
    external_id: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = Field(None, max_length=5000)
    priority: TicketPriority = Field(default=TicketPriority.MEDIUM)
    category: str | None = Field(None, max_length=100)
    assignee: str | None = Field(None, max_length=200)


class TicketCreate(TicketBase):
    """Schema for creating a ticket."""
    status: TicketStatus = Field(default=TicketStatus.OPEN)
    created_at: datetime | None = None
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None


class TicketUpdate(BaseModel):
    """Schema for updating a ticket."""
    title: str | None = Field(None, max_length=500)
    description: str | None = Field(None, max_length=5000)
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    category: str | None = Field(None, max_length=100)
    assignee: str | None = Field(None, max_length=200)
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None


class TicketResponse(TicketBase):
    """Schema for ticket response."""
    id: int
    status: TicketStatus
    created_at: datetime
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    
    model_config = {"from_attributes": True}


class TicketListParams(BaseModel):
    """Query parameters for listing tickets."""
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    category: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=100, ge=1, le=1000)
