"""Service for calculating SLA violations."""

from datetime import datetime, timedelta, date
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.sla_rule import SLARule
from app.models.violation import SLAViolation, ViolationType


class SLACalculator:
    """Service for checking and recording SLA violations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self._rules_cache: dict[TicketPriority, SLARule] = {}
    
    async def load_rules(self) -> dict[TicketPriority, SLARule]:
        """Load active SLA rules into cache."""
        result = await self.session.execute(
            select(SLARule).where(SLARule.is_active == True)
        )
        rules = result.scalars().all()
        self._rules_cache = {rule.priority: rule for rule in rules}
        return self._rules_cache
    
    def get_rule(self, priority: TicketPriority) -> Optional[SLARule]:
        """Get SLA rule for a priority level."""
        return self._rules_cache.get(priority)
    
    def check_response_sla(
        self,
        ticket: Ticket,
        rule: SLARule
    ) -> Optional[SLAViolation]:
        """
        Check if ticket violates response time SLA.
        
        Returns SLAViolation if violated, None otherwise.
        """
        if not ticket.first_response_at:
            # No response yet - can't determine violation
            return None
        
        expected_time = ticket.created_at + timedelta(hours=rule.response_time_hours)
        
        if ticket.first_response_at > expected_time:
            exceeded_seconds = (ticket.first_response_at - expected_time).total_seconds()
            return SLAViolation(
                ticket_id=ticket.id,
                violation_type=ViolationType.RESPONSE,
                expected_time=expected_time,
                actual_time=ticket.first_response_at,
                exceeded_by_seconds=exceeded_seconds
            )
        
        return None
    
    def check_resolution_sla(
        self,
        ticket: Ticket,
        rule: SLARule
    ) -> Optional[SLAViolation]:
        """
        Check if ticket violates resolution time SLA.
        
        Returns SLAViolation if violated, None otherwise.
        """
        if not ticket.resolved_at:
            # Not resolved yet - can't determine violation
            return None
        
        expected_time = ticket.created_at + timedelta(hours=rule.resolution_time_hours)
        
        if ticket.resolved_at > expected_time:
            exceeded_seconds = (ticket.resolved_at - expected_time).total_seconds()
            return SLAViolation(
                ticket_id=ticket.id,
                violation_type=ViolationType.RESOLUTION,
                expected_time=expected_time,
                actual_time=ticket.resolved_at,
                exceeded_by_seconds=exceeded_seconds
            )
        
        return None
    
    async def check_ticket(self, ticket: Ticket) -> list[SLAViolation]:
        """
        Check a single ticket for all SLA violations.
        
        Returns list of new violations found.
        """
        if not self._rules_cache:
            await self.load_rules()
        
        rule = self.get_rule(ticket.priority)
        if not rule:
            return []
        
        violations = []
        
        # Check response SLA
        response_violation = self.check_response_sla(ticket, rule)
        if response_violation:
            # Check if violation already exists
            existing = await self._get_existing_violation(
                ticket.id,
                ViolationType.RESPONSE
            )
            if not existing:
                violations.append(response_violation)
        
        # Check resolution SLA
        resolution_violation = self.check_resolution_sla(ticket, rule)
        if resolution_violation:
            existing = await self._get_existing_violation(
                ticket.id,
                ViolationType.RESOLUTION
            )
            if not existing:
                violations.append(resolution_violation)
        
        return violations
    
    async def _get_existing_violation(
        self,
        ticket_id: int,
        violation_type: ViolationType
    ) -> Optional[SLAViolation]:
        """Check if a violation already exists for this ticket and type."""
        result = await self.session.execute(
            select(SLAViolation).where(
                and_(
                    SLAViolation.ticket_id == ticket_id,
                    SLAViolation.violation_type == violation_type
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def process_tickets_for_date(
        self,
        target_date: date
    ) -> tuple[int, list[SLAViolation]]:
        """
        Process all tickets created on a specific date for SLA violations.
        
        Returns tuple of (tickets_processed, new_violations).
        """
        await self.load_rules()
        
        # Get tickets created on the target date
        start_of_day = datetime.combine(target_date, datetime.min.time())
        end_of_day = datetime.combine(target_date, datetime.max.time())
        
        result = await self.session.execute(
            select(Ticket).where(
                and_(
                    Ticket.created_at >= start_of_day,
                    Ticket.created_at <= end_of_day
                )
            )
        )
        tickets = result.scalars().all()
        
        all_violations = []
        for ticket in tickets:
            violations = await self.check_ticket(ticket)
            all_violations.extend(violations)
        
        # Save all new violations
        for violation in all_violations:
            self.session.add(violation)
        
        await self.session.commit()
        
        return len(tickets), all_violations
    
    async def process_all_pending_tickets(self) -> tuple[int, list[SLAViolation]]:
        """
        Process all tickets that might have new violations.
        
        Checks tickets that are resolved but might not have been checked yet.
        Returns tuple of (tickets_processed, new_violations).
        """
        await self.load_rules()
        
        # Get all tickets that have response or resolution times set
        result = await self.session.execute(
            select(Ticket).where(
                (Ticket.first_response_at.isnot(None)) | 
                (Ticket.resolved_at.isnot(None))
            )
        )
        tickets = result.scalars().all()
        
        all_violations = []
        for ticket in tickets:
            violations = await self.check_ticket(ticket)
            all_violations.extend(violations)
        
        # Save all new violations
        for violation in all_violations:
            self.session.add(violation)
        
        await self.session.commit()
        
        return len(tickets), all_violations
