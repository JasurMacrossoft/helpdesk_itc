from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.database import engine
from backend.models.db import Base, Staff
from backend.routers import tickets, staff, solutions, auth, notifications, systems, users, group_messages
from backend.services.vector_store import ensure_collection
import uuid
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


async def ensure_default_admin():
    async with AsyncSession(engine, expire_on_commit=False) as db:
        result = await db.execute(select(Staff).where(Staff.username == "admin"))
        existing = result.scalar_one_or_none()

        if existing:
            if not pwd_context.verify("admin", existing.password_hash):
                existing.password_hash = pwd_context.hash("admin")
                await db.commit()
                logger.info("Reset default admin password to admin")
            else:
                logger.info("Default admin already exists and password is valid")
            return

        default_admin = Staff(
            id=uuid.uuid4(),
            username="admin",
            password_hash=pwd_context.hash("admin"),
            full_name="Administrator",
            role="admin",
            is_active=True,
        )
        db.add(default_admin)
        await db.commit()
        logger.info("Created default admin account: admin/admin")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables ready")
    await ensure_default_admin()
    await ensure_collection()
    yield
    await engine.dispose()


app = FastAPI(
    title="HelpDesk API",
    version="1.0.0",
    description="Helpdesk ticketing system API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,      prefix="/api/auth",      tags=["auth"])
app.include_router(tickets.router,   prefix="/api/tickets",   tags=["tickets"])
app.include_router(staff.router,     prefix="/api/staff",     tags=["staff"])
app.include_router(systems.router,   prefix="/api/systems",   tags=["systems"])
app.include_router(users.router,     prefix="/api/users",     tags=["users"])
app.include_router(solutions.router,       prefix="/api/solutions",       tags=["solutions"])
app.include_router(notifications.router,  prefix="/api",                tags=["notifications"])
app.include_router(group_messages.router, prefix="/api/group-messages", tags=["group-messages"])


@app.get("/health")
async def health():
    return {"status": "ok"}
