from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from backend.models.database import get_db
from backend.models.db import TelegramUser

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────

class TelegramUserCreate(BaseModel):
    telegram_id: int
    phone_number: Optional[str] = None
    preferred_language: str = "en"
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    # Extended profile fields
    full_name: Optional[str] = None
    pinfl: Optional[str] = None
    region: Optional[str] = None
    district: Optional[str] = None
    organisation_name: Optional[str] = None


class TelegramUserOut(BaseModel):
    id: str
    telegram_id: int
    phone_number: Optional[str]
    preferred_language: str
    first_name: Optional[str]
    last_name: Optional[str]
    full_name: Optional[str]
    pinfl: Optional[str]
    region: Optional[str]
    district: Optional[str]
    organisation_name: Optional[str]
    profile_complete: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Routes ───────────────────────────────────────────────────────────────────

@router.post("/telegram", response_model=TelegramUserOut, status_code=201)
async def create_or_update_telegram_user(body: TelegramUserCreate, db: AsyncSession = Depends(get_db)):
    """Create or update a Telegram user."""
    result = await db.execute(select(TelegramUser).where(TelegramUser.telegram_id == body.telegram_id))
    user = result.scalar_one_or_none()

    if user:
        # Update existing user — only overwrite non-None values
        if body.phone_number:
            user.phone_number = body.phone_number
        if body.first_name:
            user.first_name = body.first_name
        if body.last_name:
            user.last_name = body.last_name
        if body.full_name:
            user.full_name = body.full_name
        if body.pinfl:
            user.pinfl = body.pinfl
        if body.region:
            user.region = body.region
        if body.district:
            user.district = body.district
        if body.organisation_name:
            user.organisation_name = body.organisation_name
        user.preferred_language = body.preferred_language
    else:
        user = TelegramUser(
            telegram_id=body.telegram_id,
            phone_number=body.phone_number,
            preferred_language=body.preferred_language,
            first_name=body.first_name,
            last_name=body.last_name,
            full_name=body.full_name,
            pinfl=body.pinfl,
            region=body.region,
            district=body.district,
            organisation_name=body.organisation_name,
        )
        db.add(user)

    await db.commit()
    await db.refresh(user)
    return _user_out(user)


@router.get("/telegram/{telegram_id}", response_model=TelegramUserOut)
async def get_telegram_user(telegram_id: int, db: AsyncSession = Depends(get_db)):
    """Get a Telegram user by telegram_id."""
    result = await db.execute(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_out(user)


@router.get("/telegram/{telegram_id}/tickets")
async def get_user_tickets(telegram_id: int, db: AsyncSession = Depends(get_db)):
    """Get all tickets for a Telegram user."""
    from backend.models.db import Ticket

    result = await db.execute(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if not user:
        return {"items": [], "total": 0}

    result = await db.execute(
        select(Ticket)
        .where(Ticket.telegram_chat_id == telegram_id)
        .order_by(Ticket.created_at.desc())
        .limit(10)
    )
    tickets = result.scalars().all()

    from backend.routers.tickets import _ticket_out
    return {
        "items": [_ticket_out(t) for t in tickets],
        "total": len(tickets),
    }


# ── Helpers ──────────────────────────────────────────────────────────────────

def _is_profile_complete(u: TelegramUser) -> bool:
    """A profile is complete when all 5 onboarding fields are filled."""
    return all([u.full_name, u.pinfl, u.region, u.district, u.organisation_name])


def _user_out(u: TelegramUser) -> TelegramUserOut:
    return TelegramUserOut(
        id=str(u.id),
        telegram_id=u.telegram_id,
        phone_number=u.phone_number,
        preferred_language=u.preferred_language,
        first_name=u.first_name,
        last_name=u.last_name,
        full_name=u.full_name,
        pinfl=u.pinfl,
        region=u.region,
        district=u.district,
        organisation_name=u.organisation_name,
        profile_complete=_is_profile_complete(u),
        created_at=u.created_at,
        updated_at=u.updated_at,
    )
