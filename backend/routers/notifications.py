"""
Notification service: backend calls Telegram Bot API directly
to push messages to users when ticket status changes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import httpx
import os

from backend.models.database import get_db
from backend.models.db import Ticket, Staff
from backend.routers.auth import get_current_staff
from sqlalchemy.orm import selectinload

router = APIRouter()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TG_API    = f"https://api.telegram.org/bot{BOT_TOKEN}"

RESOLUTION_TEXTS = {
    "en": "✅ Your ticket #{num} has been marked as resolved by our team.\n\nWas your issue actually resolved?",
    "ru": "✅ Ваш тикет #{num} отмечен как решённый.\n\nПроблема действительно решена?",
    "uz": "✅ #{num}-murojaat hal qilingan deb belgilandi.\n\nMuammo haqiqatan hal qilindimi?",
}

YES_TEXTS = {"en": "✅ Yes, resolved", "ru": "✅ Да, решена", "uz": "✅ Ha, hal qilindi"}
NO_TEXTS  = {"en": "❌ No, still issue", "ru": "❌ Нет, проблема осталась", "uz": "❌ Yo'q, muammo bor"}

MSG_TEXTS = {
    "en": "💬 Message from support team:\n\n{body}",
    "ru": "💬 Сообщение от службы поддержки:\n\n{body}",
    "uz": "💬 Qo'llab-quvvatlash xizmatidan xabar:\n\n{body}",
}

ESCALATION_TEXT = (
    "⚠️ Ticket #{num} was reported as <b>NOT resolved</b> by the user.\n\n"
    "<b>System:</b> {system}\n"
    "<b>Region:</b> {region}\n"
    "<b>Reporter:</b> {employee}\n\n"
    "<b>Description:</b>\n{description}"
)


async def send_telegram_message(chat_id: int, text: str, reply_markup: dict = None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        import json
        payload["reply_markup"] = json.dumps(reply_markup)
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(f"{TG_API}/sendMessage", json=payload)
        return resp.status_code == 200


async def escalate_unresolved_to_supervisors(db: AsyncSession, ticket: Ticket) -> int:
    """Notify active supervisors when a user reports a ticket as unresolved.

    Scope: a supervisor matches if they are assigned to the ticket's system,
    or have no system restriction at all (any-system supervisor). If the
    ticket has no system_id, all active supervisors are notified.
    Returns the number of Telegram messages successfully sent.
    """
    stmt = (
        select(Staff)
        .where(Staff.role == "supervisor", Staff.is_active.is_(True))
        .options(selectinload(Staff.systems))
    )
    result = await db.execute(stmt)
    supervisors = result.scalars().all()

    matches: list[Staff] = []
    for sup in supervisors:
        sys_ids = [s.id for s in (sup.systems or [])]
        if ticket.system_id is None or not sys_ids or ticket.system_id in sys_ids:
            matches.append(sup)

    system_name = ticket.system.name if ticket.system else "—"
    text = ESCALATION_TEXT.format(
        num=ticket.ticket_number,
        system=system_name,
        region=ticket.region or "—",
        employee=ticket.employee_name,
        description=ticket.description,
    )

    sent = 0
    for sup in matches:
        if not sup.tg_user_id:
            continue
        ok = await send_telegram_message(sup.tg_user_id, text)
        if ok:
            sent += 1
    return sent


@router.post("/tickets/{ticket_id}/notify-resolved")
async def notify_resolved(
    ticket_id: str,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Send resolution confirmation prompt to user via Telegram."""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, "Ticket not found")

    lang = ticket.language or "en"
    text = RESOLUTION_TEXTS.get(lang, RESOLUTION_TEXTS["en"]).replace("{num}", str(ticket.ticket_number))

    reply_markup = {
        "inline_keyboard": [[
            {"text": YES_TEXTS.get(lang, YES_TEXTS["en"]), "callback_data": f"resolved:yes:{ticket_id}"},
            {"text": NO_TEXTS.get(lang, NO_TEXTS["en"]),  "callback_data": f"resolved:no:{ticket_id}"},
        ]]
    }

    ok = await send_telegram_message(ticket.telegram_chat_id, text, reply_markup)
    return {"ok": ok}


class MessageBody(BaseModel):
    body: str


@router.post("/tickets/{ticket_id}/notify-message")
async def notify_message(
    ticket_id: str,
    body: MessageBody,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Forward agent message to user via Telegram."""
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, "Ticket not found")

    lang = ticket.language or "en"
    text = MSG_TEXTS.get(lang, MSG_TEXTS["en"]).format(body=body.body)
    ok = await send_telegram_message(ticket.telegram_chat_id, text)
    return {"ok": ok}


@router.get("/tickets/by-chat/{chat_id}")
async def tickets_by_chat(chat_id: int, db: AsyncSession = Depends(get_db)):
    """Public endpoint — returns tickets for a given Telegram chat_id."""
    result = await db.execute(
        select(Ticket).where(Ticket.telegram_chat_id == chat_id)
        .order_by(Ticket.created_at.desc()).limit(10)
    )
    tickets = result.scalars().all()
    return {
        "items": [
            {
                "id": str(t.id),
                "ticket_number": t.ticket_number,
                "is_name": t.is_name,
                "status": t.status,
                "description": t.description,
                "created_at": t.created_at.isoformat(),
            }
            for t in tickets
        ]
    }
