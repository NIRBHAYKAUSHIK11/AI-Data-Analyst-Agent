"""Tests for advanced analytics endpoints (forecast / anomaly / segment)."""
from __future__ import annotations

import os

import pandas as pd
import pytest

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")


def test_forecast_linear_fallback_runs():
    from app.services.forecasting_engine import forecast_series

    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=30, freq="D"),
            "value": [i + (i % 7) for i in range(30)],
        }
    )
    fcst = forecast_series(df, "date", "value", horizon_days=5)
    assert fcst.horizon_days == 5
    assert len(fcst.predictions) == 5
    assert fcst.model in {"prophet", "linear_regression"}


def test_anomaly_detection_isoforest():
    from app.services.forecasting_engine import detect_anomalies_isoforest

    series = [1, 1, 1, 1, 100, 1, 1, 1, 1, 1]  # 100 is clearly an outlier
    df = pd.DataFrame({"value": series})
    anomalies = detect_anomalies_isoforest(df, "value", contamination=0.05)
    assert any(a["row_index"] == 4 for a in anomalies)