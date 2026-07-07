"""Forecasting & anomaly detection using Prophet (preferred) and scikit-learn."""
from __future__ import annotations

import importlib
import math
import warnings
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.services.analytics_engine import AnalyticsReport


@dataclass
class Forecast:
    horizon_days: int
    predictions: List[Dict[str, Any]]  # [{ds, yhat, yhat_lower, yhat_upper}]
    model: str
    metrics: Dict[str, float]


def _try_prophet():
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return importlib.import_module("prophet")
    except Exception:  # pragma: no cover
        return None


def forecast_series(
    ts_df: pd.DataFrame,
    date_col: str,
    value_col: str,
    horizon_days: int = 30,
) -> Forecast:
    """Forecast a single time series. Falls back to linear regression if Prophet is unavailable."""
    df = ts_df[[date_col, value_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna().sort_values(date_col).rename(columns={date_col: "ds", value_col: "y"})

    if df.empty:
        return Forecast(horizon_days=horizon_days, predictions=[], model="none", metrics={})

    Prophet = _try_prophet()
    if Prophet is not None and len(df) >= 10:
        m = Prophet.Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m.fit(df)
        future = m.make_future_dataframe(periods=horizon_days)
        fcst = m.predict(future)
        tail = fcst.tail(horizon_days)[["ds", "yhat", "yhat_lower", "yhat_upper"]]
        predictions = [
            {
                "ds": d.strftime("%Y-%m-%d"),
                "yhat": float(y),
                "yhat_lower": float(lo),
                "yhat_upper": float(hi),
            }
            for d, y, lo, hi in tail.itertuples(index=False)
        ]
        # Quick in-sample MAPE
        mape = float(((df["y"] - fcst["yhat"].iloc[: len(df)]).abs() / df["y"].replace(0, np.nan)).mean() * 100)
        return Forecast(
            horizon_days=horizon_days,
            predictions=predictions,
            model="prophet",
            metrics={"mape_pct": round(mape, 2)},
        )

    # Fallback: simple linear trend
    xs = np.arange(len(df)).reshape(-1, 1)
    ys = df["y"].values.astype(float)
    from sklearn.linear_model import LinearRegression

    model = LinearRegression().fit(xs, ys)
    future_x = np.arange(len(df), len(df) + horizon_days).reshape(-1, 1)
    yhat = model.predict(future_x)
    predictions = []
    for i, day in enumerate(pd.date_range(df["ds"].max() + pd.Timedelta(days=1), periods=horizon_days)):
        predictions.append({"ds": day.strftime("%Y-%m-%d"), "yhat": float(yhat[i])})
    return Forecast(horizon_days=horizon_days, predictions=predictions, model="linear_regression", metrics={})


def detect_anomalies_isoforest(
    ts_df: pd.DataFrame,
    value_col: str,
    contamination: float = 0.05,
) -> List[Dict[str, Any]]:
    """Use Isolation Forest to flag outlier rows in a numeric series."""
    if ts_df.empty or value_col not in ts_df.columns:
        return []
    values = pd.to_numeric(ts_df[value_col], errors="coerce").fillna(0).values.reshape(-1, 1)
    if len(values) < 10:
        return []
    iso = IsolationForest(contamination=contamination, random_state=42)
    labels = iso.fit_predict(values)
    anomalies: List[Dict[str, Any]] = []
    for i, label in enumerate(labels):
        if label == -1:
            anomalies.append({"row_index": int(i), "value": float(values[i][0])})
    return anomalies
