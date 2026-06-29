from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update, text
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid

from backend.models.database import get_db
from backend.models.db import Ticket, Message, System, AuditLog, Staff
from backend.routers.auth import get_current_staff
import os

GROUP_CHAT_ID = os.getenv("GROUP_CHAT_ID")

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────

class TicketCreate(BaseModel):
    organisation_name: Optional[str] = None
    employee_name: str
    contact: str
    system_id: Optional[str] = None
    is_name: Optional[str] = None
    region: Optional[str] = None
    description: str
    language: str = "en"
    telegram_chat_id: int


class TicketOut(BaseModel):
    id: str
    ticket_number: int
    organisation_name: Optional[str]
    employee_name: str
    phone: Optional[str]
    is_name: str
    system_id: Optional[str]
    system_name: Optional[str]
    region: Optional[str]
    description: str
    language: str
    status: str
    telegram_chat_id: int
    assigned_to: Optional[str]
    resolved_by_user: Optional[bool]
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class MessageCreate(BaseModel):
    body: str
    sender: str = "agent"


class MessageOut(BaseModel):
    id: str
    ticket_id: str
    sender: str
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StatusUpdate(BaseModel):
    status: str
    assigned_to: Optional[str] = None


class ResolutionFeedback(BaseModel):
    resolved: bool


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _log(db: AsyncSession, ticket_id, actor: str, action: str, detail: dict = None):
    log = AuditLog(ticket_id=ticket_id, actor=actor, action=action, detail=detail)
    db.add(log)


# ── Routes ───────────────────────────────────────────────────────────────────

@router.post("/", response_model=TicketOut, status_code=201)
async def create_ticket(body: TicketCreate, db: AsyncSession = Depends(get_db)):

    # Get next ticket number from sequence
    try:
        ticket_number_result = await db.execute(text("SELECT nextval('tickets_ticket_number_seq'::regclass)"))
        ticket_number = ticket_number_result.scalar()
    except Exception as e:
        # Fallback: if sequence doesn't exist, get max ticket_number and increment
        max_result = await db.execute(select(func.max(Ticket.ticket_number)))
        max_ticket = max_result.scalar() or 0
        ticket_number = max_ticket + 1

    ticket_data = body.model_dump()
    phone = None
    if "contact" in ticket_data:
        contact_value = ticket_data.pop("contact")
        # contact may include name and phone separated by comma or semicolon
        if "," in contact_value:
            parts = [p.strip() for p in contact_value.split(",", 1)]
            ticket_data["employee_name"] = parts[0] or ticket_data.get("employee_name")
            phone = parts[1] if len(parts) > 1 else None
        elif ";" in contact_value:
            parts = [p.strip() for p in contact_value.split(";", 1)]
            ticket_data["employee_name"] = parts[0] or ticket_data.get("employee_name")
            phone = parts[1] if len(parts) > 1 else None
        else:
            ticket_data["employee_name"] = contact_value
            phone = None

    system_id = None
    if ticket_data.get("system_id"):
        try:
            system_uid = uuid.UUID(ticket_data["system_id"])
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid system_id")
        system = await db.get(System, system_uid)
        if not system:
            raise HTTPException(status_code=404, detail="System not found")
        ticket_data["is_name"] = system.name
        system_id = system.id

    ticket_data["phone"] = phone
    ticket_data["system_id"] = system_id
    if not ticket_data.get("is_name"):
        raise HTTPException(status_code=400, detail="System is required")

    ticket = Ticket(
        ticket_number=ticket_number,
        organisation_name=ticket_data.get("organisation_name"),
        employee_name=ticket_data["employee_name"],
        phone=ticket_data.get("phone"),
        is_name=ticket_data["is_name"],
        system_id=ticket_data.get("system_id"),
        region=ticket_data.get("region"),
        description=ticket_data["description"],
        language=ticket_data.get("language", "en"),
        telegram_chat_id=ticket_data["telegram_chat_id"],
    )
    db.add(ticket)
    await db.flush()

    # Save initial description as first message
    msg = Message(ticket_id=ticket.id, sender="user", body=body.description)
    db.add(msg)
    await _log(db, ticket.id, "bot", "ticket_created")
    await db.commit()
    await db.refresh(ticket)

    # Notify system-specific group chat if set
    if system_id:
        try:
            system = await db.get(System, system_id)
            group_chat_id = system.group_id if system else None
            if group_chat_id:
                result_staff = await db.execute(
                    select(Staff).where(Staff.systems.any(id=system_id), Staff.is_active == True)
                )
                responsible_staff = result_staff.scalars().all()
                tags = []
                for s in responsible_staff:
                    if s.tg_username:
                        username = s.tg_username.replace("@", "")
                        tags.append(f"@{username}")
                result_count = await db.execute(
                    select(func.count(Ticket.id)).where(Ticket.system_id == system_id, Ticket.status == 'open')
                )
                open_count = result_count.scalar()
                tag_str = " ".join(tags) + " " if tags else ""
                notification_text = (
                    f"🎫 <b>New ticket #{ticket.ticket_number} created for {ticket.is_name}</b>\n\n"
                    f"{tag_str}you have {open_count} open tickets to review."
                )
                from backend.routers.notifications import send_telegram_message
                await send_telegram_message(group_chat_id, notification_text)
        except Exception as e:
            import logging
            logging.error(f"Failed to send group chat notification: {e}")

    return _ticket_out(ticket)


@router.get("/", response_model=dict)
async def list_tickets(
    status: Optional[str] = Query(None),
    is_name: Optional[str] = Query(None),
    system_id: Optional[str] = Query(None),
    assigned_to: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    escalated: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    q = select(Ticket).order_by(Ticket.created_at.desc())
    if status:
        q = q.where(Ticket.status == status)
    if is_name:
        q = q.where(Ticket.is_name.ilike(f"%{is_name}%"))
    if system_id:
        try:
            q = q.where(Ticket.system_id == uuid.UUID(system_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid system_id")

    if region:
        q = q.where(Ticket.region == region)

    if assigned_to:
        q = q.where(Ticket.assigned_to == assigned_to)

    if escalated:
        q = q.where(Ticket.resolved_by_user.is_(False))

    total = await db.scalar(select(func.count()).select_from(q.subquery()))
    q = q.options(selectinload(Ticket.system))
    result = await db.execute(q.offset((page - 1) * page_size).limit(page_size))
    tickets = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_ticket_out(t) for t in tickets],
    }


@router.get("/stats")
async def stats(db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    rows = await db.execute(
        select(Ticket.status, func.count(Ticket.id)).group_by(Ticket.status)
    )
    counts = {row[0]: row[1] for row in rows}
    escalated = await db.scalar(
        select(func.count(Ticket.id)).where(Ticket.resolved_by_user.is_(False))
    )
    return {
        "open": counts.get("open", 0),
        "in_progress": counts.get("in_progress", 0),
        "resolved": counts.get("resolved", 0),
        "closed": counts.get("closed", 0),
        "escalated": escalated or 0,
        "total": sum(counts.values()),
    }


@router.get("/{ticket_id}", response_model=TicketOut)
async def get_ticket(ticket_id: str, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    ticket = await _get_or_404(db, ticket_id)
    return _ticket_out(ticket)


@router.patch("/{ticket_id}/status")
async def update_status(
    ticket_id: str,
    body: StatusUpdate,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    ticket = await _get_or_404(db, ticket_id)
    old_status = ticket.status
    ticket.status = body.status
    if body.assigned_to:
        ticket.assigned_to = uuid.UUID(body.assigned_to)
    if body.status in ("resolved", "closed"):
        ticket.closed_at = datetime.utcnow()
    await _log(db, ticket.id, current.username, "status_changed",
               {"from": old_status, "to": body.status})
    await db.commit()
    return {"ok": True, "status": ticket.status}


@router.post("/{ticket_id}/messages", response_model=MessageOut, status_code=201)
async def add_message(
    ticket_id: str,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    ticket = await _get_or_404(db, ticket_id)
    msg = Message(ticket_id=ticket.id, sender=body.sender, body=body.body)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return _msg_out(msg)


@router.get("/{ticket_id}/messages", response_model=List[MessageOut])
async def get_messages(
    ticket_id: str,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    await _get_or_404(db, ticket_id)
    result = await db.execute(
        select(Message).where(Message.ticket_id == uuid.UUID(ticket_id)).order_by(Message.created_at)
    )
    return [_msg_out(m) for m in result.scalars().all()]


@router.post("/{ticket_id}/resolution-feedback")
async def resolution_feedback(ticket_id: str, body: ResolutionFeedback, db: AsyncSession = Depends(get_db)):
    """Called by the bot when user answers 'was your issue resolved?'"""
    from backend.routers.notifications import escalate_unresolved_to_supervisors

    ticket = await _get_or_404(db, ticket_id)
    ticket.resolved_by_user = body.resolved
    escalated = 0
    if body.resolved:
        ticket.status = "closed"
        ticket.closed_at = datetime.utcnow()
    else:
        # User says the issue is still not resolved → reopen and escalate.
        ticket.status = "open"
        ticket.closed_at = None
        await _log(db, ticket.id, "user", "ticket_reopened", {"reason": "user_unresolved"})
        escalated = await escalate_unresolved_to_supervisors(db, ticket)
        await _log(db, ticket.id, "system", "escalated_to_supervisors", {"notified": escalated})
    await _log(db, ticket.id, "user", "resolution_feedback", {"resolved": body.resolved})
    await db.commit()
    return {"ok": True, "resolved": body.resolved, "escalated": escalated}


# ── Private helpers ───────────────────────────────────────────────────────────

async def _get_or_404(db: AsyncSession, ticket_id: str) -> Ticket:
    try:
        uid = uuid.UUID(ticket_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ticket ID")
    result = await db.execute(
        select(Ticket).where(Ticket.id == uid).options(selectinload(Ticket.system))
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def _ticket_out(t: Ticket) -> TicketOut:
    return TicketOut(
        id=str(t.id),
        ticket_number=t.ticket_number,
        organisation_name=t.organisation_name,
        employee_name=t.employee_name,
        phone=t.phone,
        is_name=t.is_name,
        system_id=str(t.system_id) if t.system_id else None,
        system_name=t.system.name if t.system else None,
        region=t.region,
        description=t.description,
        language=t.language,
        status=t.status,
        telegram_chat_id=t.telegram_chat_id,
        assigned_to=str(t.assigned_to) if t.assigned_to else None,
        resolved_by_user=t.resolved_by_user,
        created_at=t.created_at,
        updated_at=t.updated_at,
        closed_at=t.closed_at,
    )


def _msg_out(m: Message) -> MessageOut:
    return MessageOut(
        id=str(m.id), ticket_id=str(m.ticket_id),
        sender=m.sender, body=m.body, created_at=m.created_at,
    )
