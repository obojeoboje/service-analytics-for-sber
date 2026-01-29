"""API endpoints for tickets management."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.schemas.ticket import TicketCreate, TicketUpdate, TicketResponse

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=list[TicketResponse])
async def list_tickets(
    priority: Optional[TicketPriority] = Query(None),
    status: Optional[TicketStatus] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    session: AsyncSession = Depends(get_session)
):
    """List tickets with optional filtering."""
    query = select(Ticket)
    
    # Apply filters
    filters = []
    if priority:
        filters.append(Ticket.priority == priority)
    if status:
        filters.append(Ticket.status == status)
    if category:
        filters.append(Ticket.category == category)
    if date_from:
        filters.append(Ticket.created_at >= date_from)
    if date_to:
        filters.append(Ticket.created_at <= date_to)
    
    if filters:
        query = query.where(and_(*filters))
    
    query = query.order_by(Ticket.created_at.desc()).offset(skip).limit(limit)
    
    result = await session.execute(query)
    return result.scalars().all()


@router.post("", response_model=TicketResponse, status_code=201)
async def create_ticket(
    ticket_data: TicketCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create a new ticket."""
    # Check for duplicate external_id
    existing = await session.execute(
        select(Ticket).where(Ticket.external_id == ticket_data.external_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=409,
            detail=f"Ticket with external_id '{ticket_data.external_id}' already exists"
        )
    
    ticket = Ticket(
        external_id=ticket_data.external_id,
        title=ticket_data.title,
        description=ticket_data.description,
        priority=ticket_data.priority,
        status=ticket_data.status,
        category=ticket_data.category,
        assignee=ticket_data.assignee,
        created_at=ticket_data.created_at or datetime.utcnow(),
        first_response_at=ticket_data.first_response_at,
        resolved_at=ticket_data.resolved_at
    )
    
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    
    return ticket


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Get a specific ticket by ID."""
    result = await session.execute(
        select(Ticket).where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    return ticket


@router.put("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    session: AsyncSession = Depends(get_session)
):
    """Update a ticket."""
    result = await session.execute(
        select(Ticket).where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Update fields
    update_data = ticket_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(ticket, field, value)
    
    await session.commit()
    await session.refresh(ticket)
    
    return ticket


@router.delete("/{ticket_id}", status_code=204)
async def delete_ticket(
    ticket_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Delete a ticket."""
    result = await session.execute(
        select(Ticket).where(Ticket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    await session.delete(ticket)
    await session.commit()
