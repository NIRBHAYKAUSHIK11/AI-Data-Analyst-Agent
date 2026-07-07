"""Customer analytics: RFM segmentation, churn risk, lifetime value heuristics."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
import pandas as pd


@dataclass
class CustomerSegment:
    segment: str
    size: int
    avg_recency: float
    avg_frequency: float
    avg_monetary: float


def rfm_segmentation(
    customers: pd.DataFrame,
    orders: pd.DataFrame,
    n_segments: int = 4,
) -> List[CustomerSegment]:
    """Compute RFM scores and bucket customers into segments."""
    cutoff = orders["created_at"].max() if "created_at" in orders.columns else pd.Timestamp.utcnow()
    rfm = (
        orders.groupby("customer_id")
        .agg(
            recency=("created_at", lambda s: (cutoff - s.max()).days),
            frequency=("id", "count"),
            monetary=("unit_price", "sum"),
        )
        .reset_index()
    )
    if rfm.empty:
        return []
    rfm["monetary"] = rfm["monetary"].astype(float)
    rfm["R"] = pd.qcut(rfm["recency"], n_segments, labels=list(range(n_segments, 0, -1))).astype(int)
    rfm["F"] = pd.qcut(rfm["frequency"].rank(method="first"), n_segments, labels=list(range(1, n_segments + 1))).astype(int)
    rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), n_segments, labels=list(range(1, n_segments + 1))).astype(int)
    rfm["score"] = rfm["R"] + rfm["F"] + rfm["M"]

    def _label(score: int) -> str:
        if score >= 10:
            return "Champions"
        if score >= 8:
            return "Loyal"
        if score >= 6:
            return "Potential Loyalists"
        if score >= 4:
            return "At Risk"
        return "Hibernating"

    rfm["segment"] = rfm["score"].apply(_label)
    grouped = (
        rfm.groupby("segment")
        .agg(
            size=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .reset_index()
    )
    return [
        CustomerSegment(
            segment=row["segment"],
            size=int(row["size"]),
            avg_recency=float(row["avg_recency"]),
            avg_frequency=float(row["avg_frequency"]),
            avg_monetary=float(row["avg_monetary"]),
        )
        for _, row in grouped.iterrows()
    ]


def churn_risk(orders: pd.DataFrame, lookback_days: int = 90) -> pd.DataFrame:
    """Estimate per-customer churn risk in [0, 1]."""
    if orders.empty:
        return pd.DataFrame(columns=["customer_id", "churn_risk"])
    cutoff = orders["created_at"].max()
    agg = (
        orders.assign(days_since=(cutoff - orders["created_at"]).dt.days)
        .groupby("customer_id")
        .agg(
            last_days=("days_since", "min"),
            orders=("id", "count"),
            spend=("unit_price", "sum"),
        )
        .reset_index()
    )
    # Higher recency → more risk; higher frequency/spend → less risk.
    norm = lambda s: (s - s.min()) / (s.max() - s.min() + 1e-9)
    agg["churn_risk"] = (
        0.7 * norm(agg["last_days"])
        - 0.3 * norm(agg["orders"])
        - 0.2 * norm(agg["spend"])
    ).clip(0, 1)
    return agg[["customer_id", "churn_risk"]].sort_values("churn_risk", ascending=False)
