"""SLA Violation model for tracking SLA breaches."""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import String, Integer, Float, DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ViolationType(str, PyEnum):
    """Type of SLA violation."""
    RESPONSE = "response"  # First response time exceeded
    RESOLUTION = "resolution"  # Resolution time exceeded


class SLAViolation(Base):
    """Model representing an SLA violation record."""
    
    __tablename__ = "sla_violations"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    ticket_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    violation_type: Mapped[ViolationType] = mapped_column(
        Enum(ViolationType),
        nullable=False,
        index=True
    )
    
    # Timestamps
    expected_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        comment="When the SLA target should have been met"
    )
    actual_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        comment="When the action actually occurred"
    )
    
    # How much the SLA was exceeded by (in seconds)
    exceeded_by_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Time exceeded in seconds"
    )
    
    detected_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationship to ticket
    ticket = relationship("Ticket", backref="violations", lazy="selectin")
    
    def __repr__(self) -> str:
        return (
            f"<SLAViolation(ticket_id={self.ticket_id}, "
            f"type={self.violation_type.value}, exceeded={self.exceeded_by_seconds}s)>"
        )
    
    @property
    def exceeded_by_hours(self) -> float:
        """Return exceeded time in hours."""
        return self.exceeded_by_seconds / 3600
