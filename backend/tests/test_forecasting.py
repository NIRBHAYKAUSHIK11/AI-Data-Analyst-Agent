"""Tests for forecasting engine."""
from __future__ import annotations

import pandas as pd

from app.services.forecasting_engine import forecast_series


def test_forecast_linear_fallback():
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
