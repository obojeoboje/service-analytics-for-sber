"""Pydantic schemas for SLA Reports."""

from datetime import date, datetime
from pydantic import BaseModel, Field

from app.models.ticket import TicketPriority


class PriorityStats(BaseModel):
    """Statistics for a single priority level."""
    priority: TicketPriority
    total_tickets: int = 0
    response_violations: int = 0
    resolution_violations: int = 0
    total_violations: int = 0
    violation_rate: float = Field(default=0.0, description="Percentage of tickets with violations")
    avg_response_exceeded_hours: float | None = None
    avg_resolution_exceeded_hours: float | None = None


class DailyReport(BaseModel):
    """Daily SLA report."""
    report_date: date
    generated_at: datetime
    
    # Overall statistics
    total_tickets: int = 0
    total_violations: int = 0
    response_violations: int = 0
    resolution_violations: int = 0
    violation_rate: float = Field(default=0.0, description="Overall violation percentage")
    
    # Threshold status
    threshold_percent: float
    threshold_exceeded: bool = False
    
    # Breakdown by priority
    by_priority: list[PriorityStats] = []
    
    # Summary
    summary: str = ""


class ReportRequest(BaseModel):
    """Request parameters for generating a report."""
    date_from: date
    date_to: date | None = None


class ReportListResponse(BaseModel):
    """Response containing multiple daily reports."""
    reports: list[DailyReport]
    total_days: int
    avg_violation_rate: float
