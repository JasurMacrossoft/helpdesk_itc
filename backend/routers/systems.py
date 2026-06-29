from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List
import uuid

from backend.models.database import get_db
from backend.models.db import System
from backend.routers.auth import get_current_staff, Staff

router = APIRouter()


class SystemCreate(BaseModel):
    name: str
    group_id: int | None = None


class SystemOut(BaseModel):
    id: str
    name: str
    group_id: int | None = None

    model_config = {"from_attributes": True}


@router.get("/", response_model=List[SystemOut])
async def list_systems(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(System).order_by(System.name))
    return [SystemOut(id=str(s.id), name=s.name, group_id=s.group_id) for s in result.scalars().all()]


@router.post("/", response_model=SystemOut, status_code=201)
async def create_system(body: SystemCreate, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    if current.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    existing = await db.execute(select(System).where(System.name == body.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="System already exists")
    system = System(name=body.name, group_id=body.group_id)
    db.add(system)
    await db.commit()
    await db.refresh(system)
    return SystemOut(id=str(system.id), name=system.name)


@router.patch("/{system_id}", response_model=SystemOut)
async def update_system(system_id: str, body: SystemCreate, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    if current.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    try:
        uid = uuid.UUID(system_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid system ID")
    system = await db.get(System, uid)
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    system.name = body.name
    system.group_id = body.group_id
    await db.commit()
    await db.refresh(system)
    return SystemOut(id=str(system.id), name=system.name, group_id=system.group_id)


@router.delete("/{system_id}", status_code=204)
async def delete_system(system_id: str, db: AsyncSession = Depends(get_db), current: Staff = Depends(get_current_staff)):
    if current.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    try:
        uid = uuid.UUID(system_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid system ID")
    system = await db.get(System, uid)
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    await db.delete(system)
    await db.commit()
    return None
