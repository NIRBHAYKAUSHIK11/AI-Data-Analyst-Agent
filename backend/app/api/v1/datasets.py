"""Dataset management endpoints."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.db.models import Dataset, User
from app.db.session import get_session
from app.schemas import DatasetConnect, DatasetOut
from app.services.connection_manager import ConnectionManager

router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Dataset not found")


@router.get("", response_model=List[DatasetOut])
async def list_datasets(
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(get_current_user),
):
    rows = (await session.execute(select(Dataset).order_by(Dataset.created_at.desc()))).scalars().all()
    return rows


@router.get("/live")
async def list_live(_user: User = Depends(get_current_user)):
    """Return all currently registered live connections (incl. demo)."""
    return [
        {
            "key": c.key,
            "kind": c.kind,
            "description": c.description,
            "is_demo": c.is_demo,
        }
        for c in ConnectionManager.list()
    ]


@router.post("/connect", response_model=DatasetOut, status_code=201)
async def connect(
    payload: DatasetConnect,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(require_roles("admin", "analyst")),
):
    info = await ConnectionManager.register(
        key=payload.name,
        kind=payload.kind,
        connection_url=payload.connection_url,
        description=payload.description or "",
    )
    # Persist metadata too
    dataset = Dataset(
        name=payload.name,
        description=payload.description,
        kind=payload.kind,
        connection_url=payload.connection_url,
        owner_id=user.id,
    )
    session.add(dataset)
    await session.commit()
    await session.refresh(dataset)
    return dataset


@router.post("/test")
async def test_connection(
    payload: DatasetConnect,
    _user: User = Depends(require_roles("admin", "analyst")),
):
    """Attempt to register + introspect; on failure return a structured error."""
    try:
        info = await ConnectionManager.register(
            key=f"_probe_{payload.name}",
            kind=payload.kind,
            connection_url=payload.connection_url,
            description="probe",
        )
        schema = await ConnectionManager.introspect(info.key)
        await ConnectionManager.dispose_all()  # reset registry — probe only
        return {"status": "ok", "tables": [t["name"] for t in schema.get("tables", [])]}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Connection failed: {exc}")


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(
    dataset_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(require_roles("admin", "analyst")),
):
    did = _to_uuid(dataset_id)
    row = (
        await session.execute(select(Dataset).where(Dataset.id == did))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if row.is_demo:
        raise HTTPException(status_code=400, detail="Cannot delete a built-in demo dataset")
    if row.owner_id and str(row.owner_id) != str(user.id):
        raise HTTPException(status_code=403, detail="Not your dataset")
    await session.delete(row)
    await session.commit()
    return None


@router.get("/{name}/schema")
async def dataset_schema(name: str, _user: User = Depends(get_current_user)):
    try:
        return await ConnectionManager.introspect(name)
    except KeyError:
        raise HTTPException(status_code=404, detail="Dataset not found")
