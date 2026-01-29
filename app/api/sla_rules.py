"""API endpoints for SLA rules management."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.sla_rule import SLARule
from app.models.ticket import TicketPriority
from app.schemas.sla_rule import SLARuleCreate, SLARuleUpdate, SLARuleResponse

router = APIRouter(prefix="/sla-rules", tags=["sla-rules"])


@router.get("", response_model=list[SLARuleResponse])
async def list_sla_rules(
    session: AsyncSession = Depends(get_session)
):
    """List all SLA rules."""
    result = await session.execute(
        select(SLARule).order_by(SLARule.priority)
    )
    return result.scalars().all()


@router.post("", response_model=SLARuleResponse, status_code=201)
async def create_sla_rule(
    rule_data: SLARuleCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create a new SLA rule."""
    # Check for existing rule with same priority
    existing = await session.execute(
        select(SLARule).where(SLARule.priority == rule_data.priority)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail=f"SLA rule for priority '{rule_data.priority.value}' already exists"
        )
    
    rule = SLARule(
        priority=rule_data.priority,
        response_time_hours=rule_data.response_time_hours,
        resolution_time_hours=rule_data.resolution_time_hours,
        description=rule_data.description
    )
    
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    
    return rule


@router.get("/{priority}", response_model=SLARuleResponse)
async def get_sla_rule(
    priority: TicketPriority,
    session: AsyncSession = Depends(get_session)
):
    """Get SLA rule for a specific priority."""
    result = await session.execute(
        select(SLARule).where(SLARule.priority == priority)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(
            status_code=404,
            detail=f"SLA rule for priority '{priority.value}' not found"
        )
    
    return rule


@router.put("/{priority}", response_model=SLARuleResponse)
async def update_sla_rule(
    priority: TicketPriority,
    rule_data: SLARuleUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update SLA rule for a specific priority."""
    result = await session.execute(
        select(SLARule).where(SLARule.priority == priority)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(
            status_code=404,
            detail=f"SLA rule for priority '{priority.value}' not found"
        )
    
    # Update fields
    update_data = rule_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(rule, field, value)
    
    await session.commit()
    await session.refresh(rule)
    
    return rule


@router.delete("/{priority}", status_code=204)
async def delete_sla_rule(
    priority: TicketPriority,
    session: AsyncSession = Depends(get_session)
):
    """Delete SLA rule for a specific priority."""
    result = await session.execute(
        select(SLARule).where(SLARule.priority == priority)
    )
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(
            status_code=404,
            detail=f"SLA rule for priority '{priority.value}' not found"
        )
    
    await session.delete(rule)
    await session.commit()
