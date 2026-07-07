"""Advanced analytics endpoints: forecasting, anomaly detection, segmentation."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, rate_limit
from app.db.models import User
from app.db.session import get_session
from app.services.connection_manager import ConnectionManager
from app.services.customer_analytics import rfm_segmentation, churn_risk
from app.services.forecasting_engine import forecast_series, detect_anomalies_isoforest
import pandas as pd

logger = structlog.get_logger(__name__)
router = APIRouter()


class ForecastRequest(BaseModel):
    dataset_id: str
    date_column: str
    value_column: str
    horizon_days: int = Field(30, ge=1, le=365)
    sql: Optional[str] = None  # optional pre-filter


class AnomalyRequest(BaseModel):
    dataset_id: str
    value_column: str
    contamination: float = 0.05
    sql: Optional[str] = None


class SegmentRequest(BaseModel):
    dataset_id: str
    n_segments: int = 4


@router.post("/forecast")
async def forecast(
    payload: ForecastRequest,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(rate_limit),
):
    sql = payload.sql or (
        f"SELECT {payload.date_column}, {payload.value_column} FROM ("
        f"SELECT * FROM information_does_not_apply"
        f") t"
    )
    try:
        rows = await ConnectionManager.execute(str(payload.dataset_id), sql)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL error: {exc}")
    if not rows:
        raise HTTPException(status_code=400, detail="No data returned by the query")
    df = pd.DataFrame(rows)
    fcst = forecast_series(df, payload.date_column, payload.value_column, payload.horizon_days)
    return {
        "model": fcst.model,
        "horizon_days": fcst.horizon_days,
        "metrics": fcst.metrics,
        "predictions": fcst.predictions,
    }


@router.post("/anomaly-detection")
async def anomaly_detection(
    payload: AnomalyRequest,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(rate_limit),
):
    sql = payload.sql or f"SELECT {payload.value_column} FROM dual"
    try:
        rows = await ConnectionManager.execute(str(payload.dataset_id), sql)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL error: {exc}")
    df = pd.DataFrame(rows)
    anomalies = detect_anomalies_isoforest(df, payload.value_column, payload.contamination)
    return {"count": len(anomalies), "anomalies": anomalies}


@router.post("/segment-customers")
async def segment_customers(
    payload: SegmentRequest,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(rate_limit),
):
    # Pull customers + orders, then run RFM.
    try:
        customers = await ConnectionManager.execute(
            str(payload.dataset_id), "SELECT * FROM customers"
        )
        orders = await ConnectionManager.execute(
            str(payload.dataset_id), "SELECT * FROM orders"
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL error: {exc}")
    if not customers or not orders:
        raise HTTPException(status_code=400, detail="Dataset is missing customers or orders tables")
    c_df = pd.DataFrame(customers)
    o_df = pd.DataFrame(orders)
    if "created_at" in o_df.columns:
        o_df["created_at"] = pd.to_datetime(o_df["created_at"], errors="coerce")
    segments = rfm_segmentation(c_df, o_df, n_segments=payload.n_segments)
    churn = churn_risk(o_df)
    return {
        "segments": [s.__dict__ for s in segments],
        "churn_top": churn.head(20).to_dict(orient="records"),
    }