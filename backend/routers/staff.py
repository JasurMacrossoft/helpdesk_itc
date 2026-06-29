from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from pydantic import BaseModel
from typing import List, Optional
import uuid
from backend.models.database import get_db
from backend.models.db import Staff, System
from backend.routers.auth import get_current_staff, hash_password

router = APIRouter()

VALID_ROLES = {"agent", "admin", "supervisor"}


class StaffCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "agent"
    tg_user_id: Optional[int] = None
    tg_username: Optional[str] = None
    system_ids: List[str] = []


class StaffOut(BaseModel):
    id: str
    username: str
    full_name: str
    role: str
    is_active: bool
    tg_user_id: Optional[int] = None
    tg_username: Optional[str] = None
    system_ids: List[str] = []


class StaffUpdate(BaseModel):
    full_name: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    tg_user_id: Optional[int] = None
    tg_username: Optional[str] = None
    system_ids: Optional[List[str]] = None


def _staff_out(s: Staff) -> StaffOut:
    return StaffOut(
        id=str(s.id),
        username=s.username,
        full_name=s.full_name,
        role=s.role,
        is_active=s.is_active,
        tg_user_id=s.tg_user_id,
        tg_username=s.tg_username,
        system_ids=[str(sys.id) for sys in (s.systems or [])],
    )


@router.get("/", response_model=dict)
async def list_staff(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    base = select(Staff).order_by(Staff.full_name)
    total = await db.scalar(select(func.count()).select_from(base.subquery()))
    result = await db.execute(base.offset((page - 1) * page_size).limit(page_size))
    items = [_staff_out(s) for s in result.scalars().all()]
    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


@router.get("/{staff_id}", response_model=StaffOut)
async def get_staff(staff_id: str, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    try:
        uid = uuid.UUID(staff_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid staff ID")
    result = await db.execute(select(Staff).where(Staff.id == uid))
    s = result.scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail="Staff not found")
    return _staff_out(s)


@router.patch("/{staff_id}", response_model=StaffOut)
async def update_staff(
    staff_id: str,
    body: StaffUpdate,
    db: AsyncSession = Depends(get_db),
    current: Staff = Depends(get_current_staff),
):
    if current.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    try:
        uid = uuid.UUID(staff_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid staff ID")
    result = await db.execute(select(Staff).where(Staff.id == uid))
    s = result.scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=404, detail="Staff not found")

    if body.full_name is not None:
        s.full_name = body.full_name
    if body.password is not None and body.password.strip():
        s.password_hash = hash_password(body.password)
    if body.role is not None:
        if body.role not in VALID_ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role; must be one of {sorted(VALID_ROLES)}")
        s.role = body.role
    if body.is_active is not None:
        s.is_active = body.is_active
    if body.tg_user_id is not None:
        s.tg_user_id = body.tg_user_id
    if body.tg_username is not None:
        s.tg_username = body.tg_username
    if body.system_ids is not None:
        system_uuids = [uuid.UUID(sid) for sid in body.system_ids]
        sys_result = await db.execute(select(System).where(System.id.in_(system_uuids)))
        s.systems = sys_result.scalars().all()

    await db.commit()
    await db.refresh(s)
    return _staff_out(s)


@router.post("/", response_model=StaffOut, status_code=201)
async def create_staff(body: StaffCreate, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    if current.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    if body.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role; must be one of {sorted(VALID_ROLES)}")
    s = Staff(username=body.username, password_hash=hash_password(body.password),
              full_name=body.full_name, role=body.role,
              tg_user_id=body.tg_user_id, tg_username=body.tg_username)
    
    if body.system_ids:
        system_uuids = [uuid.UUID(sys_id) for sys_id in body.system_ids]
        result = await db.execute(select(System).where(System.id.in_(system_uuids)))
        systems = result.scalars().all()
        s.systems = systems

    db.add(s)
    await db.commit()
    await db.refresh(s)
    return _staff_out(s)
