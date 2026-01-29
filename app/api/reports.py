"""API endpoints for SLA reports."""

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas.report import DailyReport, ReportListResponse
from app.services.report_generator import ReportGenerator
from app.services.sla_calculator import SLACalculator

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/daily", response_model=DailyReport)
async def get_daily_report(
    report_date: Optional[date] = Query(None, description="Date for report (defaults to yesterday)"),
    session: AsyncSession = Depends(get_session)
):
    """
    Get daily SLA report for a specific date.
    
    If no date provided, returns report for yesterday.
    """
    if report_date is None:
        report_date = date.today() - timedelta(days=1)
    
    generator = ReportGenerator(session)
    report = await generator.generate_daily_report(report_date)
    
    return report


@router.get("/range", response_model=ReportListResponse)
async def get_reports_range(
    date_from: date = Query(..., description="Start date"),
    date_to: Optional[date] = Query(None, description="End date (defaults to today)"),
    session: AsyncSession = Depends(get_session)
):
    """Get SLA reports for a date range."""
    if date_to is None:
        date_to = date.today()
    
    if date_from > date_to:
        raise HTTPException(
            status_code=400,
            detail="date_from must be before or equal to date_to"
        )
    
    # Limit range to prevent excessive queries
    max_days = 31
    if (date_to - date_from).days > max_days:
        raise HTTPException(
            status_code=400,
            detail=f"Date range cannot exceed {max_days} days"
        )
    
    generator = ReportGenerator(session)
    reports = await generator.generate_period_report(date_from, date_to)
    
    # Calculate averages
    total_days = len(reports)
    avg_violation_rate = 0.0
    if total_days > 0:
        avg_violation_rate = sum(r.violation_rate for r in reports) / total_days
    
    return ReportListResponse(
        reports=reports,
        total_days=total_days,
        avg_violation_rate=round(avg_violation_rate, 2)
    )


@router.post("/generate", response_model=DailyReport)
async def generate_report(
    report_date: Optional[date] = Query(None, description="Date to generate report for"),
    recalculate: bool = Query(False, description="Recalculate SLA violations before generating"),
    session: AsyncSession = Depends(get_session)
):
    """
    Manually trigger report generation.
    
    Optionally recalculate SLA violations before generating the report.
    """
    if report_date is None:
        report_date = date.today() - timedelta(days=1)
    
    # Optionally recalculate violations
    if recalculate:
        calculator = SLACalculator(session)
        tickets_processed, violations_found = await calculator.process_tickets_for_date(report_date)
    
    # Generate report
    generator = ReportGenerator(session)
    report = await generator.generate_daily_report(report_date)
    
    return report
