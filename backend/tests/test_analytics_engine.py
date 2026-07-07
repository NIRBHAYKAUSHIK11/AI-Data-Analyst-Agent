"""Tests for analytics engine."""
from __future__ import annotations

from app.services.analytics_engine import AnalyticsEngine


def test_analyze_simple():
    rows = [
        ["2024-01-01", 100],
        ["2024-02-01", 200],
        ["2024-03-01", 300],
        ["2024-04-01", 400],
        ["2024-05-01", 1000],  # outlier
    ]
    engine = AnalyticsEngine()
    report = engine.analyze(["date", "revenue"], rows, time_column="date", value_columns=["revenue"])
    assert report.row_count == 5
    assert report.numeric_summary["revenue"]["mean"] > 0
    assert any(a["column"] == "revenue" for a in report.anomalies)
    assert any(t["column"] == "revenue" and t["direction"] == "up" for t in report.trends)
