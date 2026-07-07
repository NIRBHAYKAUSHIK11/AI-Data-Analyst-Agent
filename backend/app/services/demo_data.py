"""Demo dataset factory: builds in-memory SQLite engines for built-in datasets.

These make the platform immediately usable without any external database
configuration. Each dataset is realistic, joinable, and has a time dimension
suitable for trend / forecasting / churn analytics.
"""
from __future__ import annotations

import os
import random
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import AsyncIterator, Dict, List

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

from app.services.connection_manager import ConnectionInfo, ConnectionManager

DEMO_KINDS: List[str] = [
    "demo_ecommerce",
    "demo_sales",
    "demo_marketing",
    "demo_finance",
    "demo_customer",
]

# Columns that constitute each demo dataset's "table" — kept as plain
# dicts to avoid the cost (and deprecation) of SQLAlchemy ORM classes when
# we just want to bulk-load pandas DataFrames.
_TABLE_SCHEMAS: Dict[str, Dict[str, str]] = {
    "customers": {
        "id": "INTEGER PRIMARY KEY",
        "name": "VARCHAR(120)",
        "email": "VARCHAR(180)",
        "region": "VARCHAR(40)",
        "segment": "VARCHAR(40)",
        "signup_date": "TIMESTAMP",
        "lifetime_value": "FLOAT",
        "churn_risk": "FLOAT",
        "last_purchase_at": "TIMESTAMP",
    },
    "products": {
        "id": "INTEGER PRIMARY KEY",
        "name": "VARCHAR(120)",
        "category": "VARCHAR(60)",
        "price": "FLOAT",
        "cost": "FLOAT",
        "launch_date": "TIMESTAMP",
    },
    "orders": {
        "id": "INTEGER PRIMARY KEY",
        "customer_id": "INTEGER",
        "product_id": "INTEGER",
        "quantity": "INTEGER",
        "unit_price": "FLOAT",
        "discount": "FLOAT",
        "region": "VARCHAR(40)",
        "channel": "VARCHAR(40)",
        "status": "VARCHAR(20)",
        "created_at": "TIMESTAMP",
    },
    "marketing_spend": {
        "id": "INTEGER PRIMARY KEY",
        "channel": "VARCHAR(40)",
        "region": "VARCHAR(40)",
        "spend": "FLOAT",
        "impressions": "INTEGER",
        "clicks": "INTEGER",
        "conversions": "INTEGER",
        "date": "TIMESTAMP",
    },
    "finance_txns": {
        "id": "INTEGER PRIMARY KEY",
        "account": "VARCHAR(60)",
        "category": "VARCHAR(60)",
        "amount": "FLOAT",
        "txn_type": "VARCHAR(20)",
        "date": "TIMESTAMP",
    },
    "sales_daily": {
        "date": "TIMESTAMP",
        "revenue": "FLOAT",
        "orders": "INTEGER",
    },
    "rfm": {
        "customer_id": "INTEGER",
        "recency": "INTEGER",
        "frequency": "INTEGER",
        "monetary": "FLOAT",
    },
}


def _create_table_ddl(table: str, schema: Dict[str, str]) -> str:
    cols = ", ".join(f"{name} {decl}" for name, decl in schema.items())
    return f'CREATE TABLE IF NOT EXISTS "{table}" ({cols})'


# --------------------------------------------------------------- factories
def _seed_ecommerce() -> Dict[str, pd.DataFrame]:
    random.seed(7); np.random.seed(7)
    regions = ["North", "South", "East", "West"]
    segments = ["SMB", "Mid-Market", "Enterprise"]
    categories = ["Electronics", "Apparel", "Home", "Sports", "Beauty"]

    customers = pd.DataFrame(
        [
            {
                "id": i + 1,
                "name": f"Customer {i+1}",
                "email": f"user{i+1}@example.com",
                "region": random.choice(regions),
                "segment": random.choice(segments),
                "signup_date": datetime(2022, 1, 1) + timedelta(days=random.randint(0, 1200)),
                "lifetime_value": round(random.uniform(200, 25_000), 2),
                "churn_risk": round(random.uniform(0, 1), 3),
                "last_purchase_at": datetime(2024, 1, 1) + timedelta(days=random.randint(0, 540)),
            }
            for i in range(400)
        ]
    )

    products = pd.DataFrame(
        [
            {
                "id": i + 1,
                "name": f"Product {i+1}",
                "category": random.choice(categories),
                "price": round(random.uniform(9, 599), 2),
                "cost": round(random.uniform(4, 240), 2),
                "launch_date": datetime(2021, 1, 1) + timedelta(days=random.randint(0, 1400)),
            }
            for i in range(60)
        ]
    )

    rows = []
    start = datetime(2023, 1, 1)
    for i in range(2500):
        cust = customers.sample(1).iloc[0]
        prod = products.sample(1).iloc[0]
        qty = random.randint(1, 5)
        unit_price = float(prod["price"]) * random.uniform(0.85, 1.10)
        discount = round(random.uniform(0, 0.25), 2)
        rows.append(
            {
                "id": i + 1,
                "customer_id": int(cust["id"]),
                "product_id": int(prod["id"]),
                "quantity": qty,
                "unit_price": round(unit_price, 2),
                "discount": discount,
                "region": cust["region"],
                "channel": random.choice(["Web", "Mobile", "Marketplace", "Sales"]),
                "status": random.choices(["completed", "refunded", "pending"], weights=[0.85, 0.05, 0.10])[0],
                "created_at": start + timedelta(days=random.randint(0, 700), hours=random.randint(0, 23)),
            }
        )
    orders = pd.DataFrame(rows)
    return {"customers": customers, "products": products, "orders": orders}


def _seed_marketing() -> Dict[str, pd.DataFrame]:
    random.seed(11); np.random.seed(11)
    regions = ["North", "South", "East", "West"]
    channels = ["Search", "Social", "Display", "Email", "Affiliate"]
    rows = []
    start = datetime(2023, 1, 1)
    for i in range(900):
        rows.append(
            {
                "id": i + 1,
                "channel": random.choice(channels),
                "region": random.choice(regions),
                "spend": round(random.uniform(50, 5000), 2),
                "impressions": random.randint(1000, 250_000),
                "clicks": random.randint(20, 8_000),
                "conversions": random.randint(0, 600),
                "date": start + timedelta(days=random.randint(0, 700)),
            }
        )
    return {"marketing_spend": pd.DataFrame(rows)}


def _seed_finance() -> Dict[str, pd.DataFrame]:
    random.seed(13); np.random.seed(13)
    accounts = ["Operating", "Marketing", "R&D", "COGS", "Tax", "Payroll"]
    categories = ["Software", "Travel", "Office", "Ads", "Servers", "Salaries", "Tax", "Refunds"]
    rows = []
    start = datetime(2023, 1, 1)
    for i in range(1500):
        rows.append(
            {
                "id": i + 1,
                "account": random.choice(accounts),
                "category": random.choice(categories),
                "amount": round(random.uniform(20, 12_000), 2),
                "txn_type": random.choices(["debit", "credit"], weights=[0.7, 0.3])[0],
                "date": start + timedelta(days=random.randint(0, 700)),
            }
        )
    return {"finance_txns": pd.DataFrame(rows)}


# --------------------------------------------------------------- bootstrap
@dataclass
class _BuiltDemo:
    path: str
    description: str
    tables: List[str]


def _build_sync_for_kind(kind: str) -> _BuiltDemo:
    """Build a fresh file-based SQLite DB populated with the dataset's tables."""
    if kind == "demo_ecommerce":
        dfs = _seed_ecommerce()
    elif kind == "demo_sales":
        # sales reuses orders/customers/products + a small aggregated 'sales_daily' view
        dfs = _seed_ecommerce()
        orders = dfs["orders"].copy()
        orders["date"] = pd.to_datetime(orders["created_at"]).dt.normalize()
        sales_daily = (
            orders.groupby("date")
            .agg(
                revenue=("unit_price", lambda s: (s * (1 - orders.loc[s.index, "discount"])).sum()),
                orders=("id", "count"),
            )
            .reset_index()
        )
        sales_daily["revenue"] = sales_daily["revenue"].round(2)
        dfs["sales_daily"] = sales_daily
    elif kind == "demo_marketing":
        dfs = _seed_marketing()
    elif kind == "demo_finance":
        dfs = _seed_finance()
    elif kind == "demo_customer":
        # customer dataset focuses on customers + orders + an rfm summary table
        dfs = _seed_ecommerce()
        orders = dfs["orders"]
        rfm = (
            orders.groupby("customer_id")
            .agg(
                recency=("created_at", lambda s: (orders["created_at"].max() - s.max()).days),
                frequency=("id", "count"),
                monetary=("unit_price", "sum"),
            )
            .reset_index()
        )
        rfm["monetary"] = rfm["monetary"].round(2)
        dfs["rfm"] = rfm
    else:
        raise ValueError(f"Unknown demo kind: {kind}")

    # Use a temp file-based SQLite (in-memory is per-connection and dies between requests)
    tmp = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
    tmp.close()
    engine = create_engine(f"sqlite:///{tmp.name}", future=True)
    with engine.begin() as conn:
        for table_name in dfs.keys():
            schema = _TABLE_SCHEMAS.get(table_name)
            if schema is None:
                # Fall back to pandas-inferred types.
                df = dfs[table_name]
                df.head(0).to_sql(table_name, con=conn, if_exists="replace", index=False)
            else:
                conn.exec_driver_sql(_create_table_ddl(table_name, schema))
        for table_name, df in dfs.items():
            df.to_sql(table_name, con=conn, if_exists="append", index=False)
    engine.dispose()
    return _BuiltDemo(
        path=tmp.name,
        description=f"Demo dataset: {kind.replace('demo_', '').title()}",
        tables=list(dfs.keys()),
    )


async def bootstrap_all_demos() -> None:
    """Build async engines for every demo dataset and register them.

    Also persists a matching ``Dataset`` row for each demo so the metadata
    listing endpoints (``GET /datasets``) return them. Without this the
    chat sidebar is empty for any user and the chat input is left
    disabled because no dataset is ever selected.
    """
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy import select

    from app.db.models import Dataset
    from app.db.session import SessionLocal

    for kind in DEMO_KINDS:
        # Idempotent — don't rebuild if the engine is already registered.
        if kind in ConnectionManager._registry:
            continue
        built = _build_sync_for_kind(kind)
        async_engine = create_async_engine(
            f"sqlite+aiosqlite:///{built.path}", future=True
        )
        info = ConnectionInfo(
            key=kind,
            kind="demo",
            description=built.description,
            engine=async_engine,
            is_demo=True,
        )
        ConnectionManager._registry[kind] = info

    # Persist metadata rows so /api/v1/datasets returns the demos.
    try:
        async with SessionLocal() as session:  # type: AsyncSession
            existing = (
                (await session.execute(select(Dataset).where(Dataset.is_demo.is_(True))))
                .scalars()
                .all()
            )
            existing_by_name = {d.name: d for d in existing}
            for kind in DEMO_KINDS:
                if kind in existing_by_name:
                    # Make sure kind/description stay in sync with current demo data.
                    row = existing_by_name[kind]
                    if row.kind != "demo" or row.description != f"Demo dataset: {kind.replace('demo_', '').title()}":
                        row.kind = "demo"
                        row.description = f"Demo dataset: {kind.replace('demo_', '').title()}"
                else:
                    session.add(
                        Dataset(
                            name=kind,
                            description=f"Demo dataset: {kind.replace('demo_', '').title()}",
                            kind="demo",
                            is_demo=True,
                        )
                    )
            await session.commit()
    except Exception:
        # Demo metadata is non-critical — don't crash startup if the metadata
        # DB is unavailable; the in-memory engines are still usable.
        import structlog

        structlog.get_logger(__name__).warning("demo_data.metadata_persist_failed")
