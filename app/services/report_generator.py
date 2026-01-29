"""Service for generating SLA reports."""

from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket, TicketPriority
from app.models.violation import SLAViolation, ViolationType
from app.models.notification import NotificationConfig
from app.schemas.report import DailyReport, PriorityStats
from app.config import settings


class ReportGenerator:
    """Service for generating SLA violation reports."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def generate_daily_report(
        self,
        report_date: date,
        threshold_percent: Optional[float] = None
    ) -> DailyReport:
        """
        Generate a daily SLA report for the specified date.
        
        Args:
            report_date: The date to generate report for
            threshold_percent: Override threshold, or use config if None
        
        Returns:
            DailyReport with all statistics
        """
        # Get threshold from config if not provided
        if threshold_percent is None:
            config = await self._get_notification_config()
            threshold_percent = config.threshold_percent if config else settings.notification_threshold_percent
        
        # Date range for the report
        start_of_day = datetime.combine(report_date, datetime.min.time())
        end_of_day = datetime.combine(report_date, datetime.max.time())
        
        # Get tickets created on this date
        tickets_result = await self.session.execute(
            select(Ticket).where(
                and_(
                    Ticket.created_at >= start_of_day,
                    Ticket.created_at <= end_of_day
                )
            )
        )
        tickets = tickets_result.scalars().all()
        ticket_ids = [t.id for t in tickets]
        
        # Get violations for these tickets
        violations = []
        if ticket_ids:
            violations_result = await self.session.execute(
                select(SLAViolation).where(
                    SLAViolation.ticket_id.in_(ticket_ids)
                )
            )
            violations = violations_result.scalars().all()
        
        # Calculate overall statistics
        total_tickets = len(tickets)
        total_violations = len(violations)
        response_violations = sum(1 for v in violations if v.violation_type == ViolationType.RESPONSE)
        resolution_violations = sum(1 for v in violations if v.violation_type == ViolationType.RESOLUTION)
        
        # Unique tickets with violations
        tickets_with_violations = len(set(v.ticket_id for v in violations))
        violation_rate = (tickets_with_violations / total_tickets * 100) if total_tickets > 0 else 0.0
        
        # Calculate by priority
        by_priority = await self._calculate_priority_stats(tickets, violations)
        
        # Check threshold
        threshold_exceeded = violation_rate > threshold_percent
        
        # Generate summary
        summary = self._generate_summary(
            report_date=report_date,
            total_tickets=total_tickets,
            violation_rate=violation_rate,
            threshold_exceeded=threshold_exceeded,
            threshold_percent=threshold_percent
        )
        
        return DailyReport(
            report_date=report_date,
            generated_at=datetime.utcnow(),
            total_tickets=total_tickets,
            total_violations=total_violations,
            response_violations=response_violations,
            resolution_violations=resolution_violations,
            violation_rate=round(violation_rate, 2),
            threshold_percent=threshold_percent,
            threshold_exceeded=threshold_exceeded,
            by_priority=by_priority,
            summary=summary
        )
    
    async def _calculate_priority_stats(
        self,
        tickets: list[Ticket],
        violations: list[SLAViolation]
    ) -> list[PriorityStats]:
        """Calculate statistics breakdown by priority."""
        stats = []
        
        for priority in TicketPriority:
            priority_tickets = [t for t in tickets if t.priority == priority]
            priority_ticket_ids = {t.id for t in priority_tickets}
            priority_violations = [v for v in violations if v.ticket_id in priority_ticket_ids]
            
            total = len(priority_tickets)
            response_v = [v for v in priority_violations if v.violation_type == ViolationType.RESPONSE]
            resolution_v = [v for v in priority_violations if v.violation_type == ViolationType.RESOLUTION]
            
            tickets_with_violations = len(set(v.ticket_id for v in priority_violations))
            rate = (tickets_with_violations / total * 100) if total > 0 else 0.0
            
            # Calculate average exceeded times
            avg_response = None
            avg_resolution = None
            
            if response_v:
                avg_response = sum(v.exceeded_by_hours for v in response_v) / len(response_v)
            if resolution_v:
                avg_resolution = sum(v.exceeded_by_hours for v in resolution_v) / len(resolution_v)
            
            stats.append(PriorityStats(
                priority=priority,
                total_tickets=total,
                response_violations=len(response_v),
                resolution_violations=len(resolution_v),
                total_violations=len(priority_violations),
                violation_rate=round(rate, 2),
                avg_response_exceeded_hours=round(avg_response, 2) if avg_response else None,
                avg_resolution_exceeded_hours=round(avg_resolution, 2) if avg_resolution else None
            ))
        
        return stats
    
    def _generate_summary(
        self,
        report_date: date,
        total_tickets: int,
        violation_rate: float,
        threshold_exceeded: bool,
        threshold_percent: float
    ) -> str:
        """Generate a human-readable summary for the report."""
        date_str = report_date.strftime("%d.%m.%Y")
        
        if total_tickets == 0:
            return f"Отчёт за {date_str}: Тикетов не зарегистрировано."
        
        status = "ВНИМАНИЕ: Превышен порог нарушений!" if threshold_exceeded else "В пределах нормы"
        
        return (
            f"Отчёт за {date_str}: "
            f"Всего тикетов: {total_tickets}, "
            f"Процент нарушений: {violation_rate:.1f}% "
            f"(порог: {threshold_percent}%). "
            f"Статус: {status}"
        )
    
    async def _get_notification_config(self) -> Optional[NotificationConfig]:
        """Get active notification configuration."""
        result = await self.session.execute(
            select(NotificationConfig).where(
                NotificationConfig.is_active == True
            ).limit(1)
        )
        return result.scalar_one_or_none()
    
    async def generate_period_report(
        self,
        date_from: date,
        date_to: date
    ) -> list[DailyReport]:
        """Generate reports for a date range."""
        reports = []
        current_date = date_from
        
        while current_date <= date_to:
            report = await self.generate_daily_report(current_date)
            reports.append(report)
            current_date += timedelta(days=1)
        
        return reports
