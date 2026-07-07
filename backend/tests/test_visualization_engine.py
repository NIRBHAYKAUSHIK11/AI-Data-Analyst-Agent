"""Tests for visualization engine."""
from __future__ import annotations

from app.services.visualization_engine import VisualizationEngine


def test_kpi_card():
    viz = VisualizationEngine()
    spec = viz.choose(["total_revenue"], [[12345.6]], "What's the total revenue?")
    assert spec is not None
    assert spec.type == "kpi"


def test_line_chart_for_time_series():
    viz = VisualizationEngine()
    rows = [
        ["2024-01-01", 100],
        ["2024-02-01", 200],
        ["2024-03-01", 300],
    ]
    spec = viz.choose(["order_date", "revenue"], rows, "Revenue over time")
    assert spec is not None
    assert spec.type == "line"
    assert spec.x == "order_date"
    assert spec.y == ["revenue"]


def test_bar_chart_for_categorical():
    viz = VisualizationEngine()
    rows = [["North", 100], ["South", 200], ["East", 300], ["West", 400]]
    spec = viz.choose(["region", "sales"], rows, "Sales by region")
    assert spec is not None
    assert spec.type == "bar"


def test_waterfall_keyword():
    viz = VisualizationEngine()
    rows = [["Q1", 100], ["Q2", 130], ["Q3", 90]]
    spec = viz.choose(["quarter", "movement"], rows, "Show waterfall bridge of movement")
    assert spec is not None
    assert spec.type == "waterfall"


def test_funnel_keyword():
    viz = VisualizationEngine()
    rows = [["Visited", 1000], ["Signed up", 600], ["Purchased", 200]]
    spec = viz.choose(["step", "users"], rows, "Conversion funnel for onboarding")
    assert spec is not None
    assert spec.type == "funnel"


def test_treemap_for_many_categories():
    viz = VisualizationEngine()
    rows = [[f"Cat{i}", 10 + i] for i in range(15)]
    spec = viz.choose(["category", "sales"], rows, "Sales by category")
    assert spec is not None
    assert spec.type == "treemap"
