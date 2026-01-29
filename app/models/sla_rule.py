"""SLA Rule model for defining SLA thresholds by priority."""

from sqlalchemy import String, Integer, Float, Boolean, Enum
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.ticket import TicketPriority


class SLARule(Base):
    """Model representing SLA rules for different ticket priorities."""
    
    __tablename__ = "sla_rules"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority),
        unique=True,
        nullable=False,
        index=True
    )
    
    # SLA thresholds in hours
    response_time_hours: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Maximum time for first response in hours"
    )
    resolution_time_hours: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Maximum time for resolution in hours"
    )
    
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    def __repr__(self) -> str:
        return (
            f"<SLARule(priority={self.priority.value}, "
            f"response={self.response_time_hours}h, resolution={self.resolution_time_hours}h)>"
        )
