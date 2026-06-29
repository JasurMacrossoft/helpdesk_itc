"""
Group messages router — stores bot mentions from Telegram group chats
and provides endpoints for the admin groups page.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import os

from sqlalchemy.dialects.postgresql import insert as pg_insert

from backend.models.database import get_db
from backend.models.db import GroupMessage, Staff, Ticket, System, TelegramChat
from backend.routers.auth import get_current_staff

router = APIRouter()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
TG_API = f"https://api.telegram.org/bot{BOT_TOKEN}"


class GroupMessageIn(BaseModel):
    group_id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    text: str
    date: Optional[str] = None
    chat_title: Optional[str] = None
    chat_type: Optional[str] = None


class ChatUpsertIn(BaseModel):
    chat_id: int
    title: Optional[str] = None
    type: Optional[str] = None
    is_active: Optional[bool] = True


class GroupMessageOut(BaseModel):
    id: str
    group_id: int
    user_id: Optional[int]
    username: Optional[str]
    text: str
    date: Optional[datetime]
    created_at: datetime


async def _upsert_chat(
    db: AsyncSession,
    chat_id: int,
    title: Optional[str],
    chat_type: Optional[str],
    is_active: Optional[bool],
):
    """Insert-or-update chat metadata. Bumps last_seen_at on every call."""
    values = {"chat_id": chat_id, "last_seen_at": datetime.utcnow()}
    updates = {"last_seen_at": datetime.utcnow()}
    if title is not None:
        values["title"] = title
        updates["title"] = title
    if chat_type is not None:
        values["type"] = chat_type
        updates["type"] = chat_type
    if is_active is not None:
        values["is_active"] = is_active
        updates["is_active"] = is_active
    stmt = pg_insert(TelegramChat).values(**values)
    stmt = stmt.on_conflict_do_update(index_elements=[TelegramChat.chat_id], set_=updates)
    await db.execute(stmt)


@router.post("/chat-upsert", status_code=204)
async def chat_upsert(body: ChatUpsertIn, db: AsyncSession = Depends(get_db)):
    """Called by the bot on my_chat_member updates to track group membership."""
    await _upsert_chat(db, body.chat_id, body.title, body.type, body.is_active)
    await db.commit()
    return None


@router.post("/", response_model=GroupMessageOut, status_code=201)
async def save_group_message(body: GroupMessageIn, db: AsyncSession = Depends(get_db)):
    """Called by the bot when it is mentioned in a group chat."""
    msg_date = None
    if body.date:
        try:
            msg_date = datetime.fromisoformat(body.date)
        except ValueError:
            pass

    # Handle /mytickets command in group — reply via Telegram API
    if "/mytickets" in body.text.lower() and body.user_id:
        await _handle_mytickets_command(body.group_id, body.user_id, body.username, db)

    gm = GroupMessage(
        group_id=body.group_id,
        user_id=body.user_id,
        username=body.username,
        text=body.text,
        date=msg_date,
    )
    db.add(gm)
    # Also refresh chat metadata so the groups list stays current.
    await _upsert_chat(db, body.group_id, body.chat_title, body.chat_type, True)
    await db.commit()
    await db.refresh(gm)
    return GroupMessageOut(
        id=str(gm.id),
        group_id=gm.group_id,
        user_id=gm.user_id,
        username=gm.username,
        text=gm.text,
        date=gm.date,
        created_at=gm.created_at,
    )


async def _handle_mytickets_command(group_id: int, user_id: int, username: Optional[str], db: AsyncSession):
    """When a staff member tags the bot with /mytickets, reply with their open ticket count."""
    import httpx
    staff_result = await db.execute(
        select(Staff).where(Staff.tg_user_id == user_id, Staff.is_active == True)
    )
    staff = staff_result.scalar_one_or_none()

    if not staff:
        text = f"@{username} — no staff account linked to your Telegram. Ask an admin to set your Telegram User ID."
    else:
        open_result = await db.execute(
            select(func.count(Ticket.id)).where(
                Ticket.assigned_to == staff.id,
                Ticket.status.in_(["open", "in_progress"]),
            )
        )
        open_count = open_result.scalar() or 0
        in_progress_result = await db.execute(
            select(func.count(Ticket.id)).where(
                Ticket.assigned_to == staff.id,
                Ticket.status == "in_progress",
            )
        )
        in_progress = in_progress_result.scalar() or 0
        name_tag = f"@{username}" if username else staff.full_name
        text = (
            f"{name_tag} — <b>{staff.full_name}</b>\n"
            f"📋 Open tickets: <b>{open_count}</b>\n"
            f"🔧 In progress: <b>{in_progress}</b>"
        )

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"{TG_API}/sendMessage",
                json={"chat_id": group_id, "text": text, "parse_mode": "HTML"},
            )
    except Exception:
        pass


@router.get("/groups")
async def list_groups(
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    """Return every Telegram chat the bot is a member of, merged with message counts
    and any System that's wired to the chat's ID."""
    # 1. Every chat we've ever tracked (added by bot, or seen historically).
    chats_result = await db.execute(select(TelegramChat))
    chats = {c.chat_id: c for c in chats_result.scalars().all()}

    # 2. Aggregate message stats per group.
    stats_result = await db.execute(
        select(
            GroupMessage.group_id,
            func.count(GroupMessage.id).label("message_count"),
            func.max(GroupMessage.created_at).label("last_message"),
        ).group_by(GroupMessage.group_id)
    )
    stats = {row.group_id: row for row in stats_result.all()}

    # 3. Systems wired to a group_id.
    systems_result = await db.execute(
        select(System).where(System.group_id.isnot(None))
    )
    system_names = {s.group_id: s.name for s in systems_result.scalars().all()}

    # Union of all known chat IDs from any source.
    all_ids = set(chats.keys()) | set(stats.keys()) | set(system_names.keys())

    groups = []
    for gid in all_ids:
        chat = chats.get(gid)
        stat = stats.get(gid)
        last_msg = stat.last_message if stat else None
        groups.append({
            "group_id": gid,
            "title": chat.title if chat else None,
            "type": chat.type if chat else None,
            "is_active": chat.is_active if chat else True,
            "system_name": system_names.get(gid),
            "message_count": stat.message_count if stat else 0,
            "last_message": last_msg.isoformat() if last_msg else None,
            "last_seen_at": chat.last_seen_at.isoformat() if chat and chat.last_seen_at else None,
        })

    # Most recently active first: prefer last_message, fall back to last_seen_at.
    def sort_key(g):
        return g["last_message"] or g["last_seen_at"] or ""
    groups.sort(key=sort_key, reverse=True)
    return groups


@router.get("/by-group/{group_id}")
async def messages_by_group(
    group_id: int,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    result = await db.execute(
        select(GroupMessage)
        .where(GroupMessage.group_id == group_id)
        .order_by(GroupMessage.created_at.desc())
        .limit(limit)
    )
    msgs = result.scalars().all()
    return [
        GroupMessageOut(
            id=str(m.id),
            group_id=m.group_id,
            user_id=m.user_id,
            username=m.username,
            text=m.text,
            date=m.date,
            created_at=m.created_at,
        )
        for m in reversed(msgs)
    ]
