#!/usr/bin/env python3
"""
Run once to bootstrap the first admin account.
Usage:
  python scripts/seed_admin.py
  python scripts/seed_admin.py --username admin --password secret123 --name "Admin User"
"""
import asyncio
import argparse
import os
from dotenv import load_dotenv

load_dotenv()


async def main(username: str, password: str, full_name: str):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy import select
    from passlib.context import CryptContext
    import uuid

    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:password@localhost:5432/helpdesk")
    engine = create_async_engine(DATABASE_URL)
    Session = async_sessionmaker(engine, expire_on_commit=False)

    pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

    # Import models to ensure tables are created
    from backend.models.db import Base, Staff
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with Session() as session:
        result = await session.execute(select(Staff).where(Staff.username == username))
        existing = result.scalar_one_or_none()
        if existing:
            print(f"✓ Staff '{username}' already exists (role: {existing.role})")
            return

        staff = Staff(
            id=uuid.uuid4(),
            username=username,
            password_hash=pwd_context.hash(password),
            full_name=full_name,
            role="admin",
            is_active=True,
        )
        session.add(staff)
        await session.commit()
        print(f"✅ Admin account created:")
        print(f"   Username : {username}")
        print(f"   Password : {password}")
        print(f"   Name     : {full_name}")
        print(f"   Role     : admin")

    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed first admin user")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="Admin1234!")
    parser.add_argument("--name",     default="System Admin")
    args = parser.parse_args()
    asyncio.run(main(args.username, args.password, args.name))
