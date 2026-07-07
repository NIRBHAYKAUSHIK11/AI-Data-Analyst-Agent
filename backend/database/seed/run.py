"""Seed demo data + default users.

Run with:
    cd backend && python -m database.seed.run
"""
from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import Dataset, User
from app.db.session import SessionLocal, init_db
from app.services.demo_data import bootstrap_all_demos

DEFAULT_USERS = [
    {"email": "admin@analyst.ai", "password": "admin123", "full_name": "Admin User", "role": "admin"},
    {"email": "analyst@analyst.ai", "password": "analyst123", "full_name": "Data Analyst", "role": "analyst"},
    {"email": "viewer@analyst.ai", "password": "viewer123", "full_name": "Read-Only Viewer", "role": "viewer"},
]

DEMO_DESCRIPTIONS = {
    "demo_ecommerce": "E-commerce store: customers, products, orders.",
    "demo_sales": "Sales analytics: orders with a daily revenue aggregate view.",
    "demo_marketing": "Marketing spend: channels, regions, impressions, conversions.",
    "demo_finance": "Finance ledger: account-level debits and credits.",
    "demo_customer": "Customer analytics: customers + RFM-ready order data.",
}


async def seed_users(session) -> None:
    for u in DEFAULT_USERS:
        existing = (await session.execute(select(User).where(User.email == u["email"]))).scalar_one_or_none()
        if existing:
            continue
        session.add(
            User(
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                full_name=u["full_name"],
                role=u["role"],
            )
        )
    await session.commit()


async def seed_datasets(session) -> None:
    for key, desc in DEMO_DESCRIPTIONS.items():
        existing = (await session.execute(select(Dataset).where(Dataset.name == key))).scalar_one_or_none()
        if existing:
            continue
        session.add(
            Dataset(
                name=key,
                description=desc,
                kind="demo",
                is_demo=True,
            )
        )
    await session.commit()


async def main() -> None:
    await init_db()
    await bootstrap_all_demos()
    async with SessionLocal() as session:
        await seed_users(session)
        await seed_datasets(session)
    print(f"Seed complete at {datetime.utcnow().isoformat()}")


if __name__ == "__main__":
    asyncio.run(main())
