"""Auto-select an appropriate chart spec for a given analytics result.

Supports line, bar, area, pie, scatter, KPI, funnel, treemap, waterfall,
heatmap, radar, gauge.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class ChartSpec:
    type: str
    title: str
    x: Optional[str] = None
    y: Optional[List[str]] = None
    series: Optional[List[Dict[str, Any]]] = None
    config: Dict[str, Any] = None  # type: ignore[assignment]


class VisualizationEngine:
    """Pick the best chart for a (columns, rows, analytics) triple."""

    FUNNEL_KEYWORDS = ("funnel", "conversion", "dropoff", "drop-off")
    WATERFALL_KEYWORDS = ("waterfall", "bridge", "step change", "movement")
    HEATMAP_KEYWORDS = ("heatmap", "heat map", "by day", "by hour", "pivot")
    RADAR_KEYWORDS = ("radar", "spider", "compare across")
    GAUGE_KEYWORDS = ("gauge", "progress", "vs target", "out of", "% of")

    def choose(
        self,
        columns: List[str],
        rows: List[List[Any]],
        question: str = "",
        analytics: Optional[Dict[str, Any]] = None,
    ) -> Optional[ChartSpec]:
        if not columns or not rows:
            return None

        analytics = analytics or {}
        n_cols = len(columns)
        n_rows = len(rows)
        q = question.lower()

        # KPI card: single numeric value, small row count
        if n_cols == 1 and n_rows == 1:
            return ChartSpec(type="kpi", title=columns[0], x=columns[0], y=[columns[0]])

        # Keyword-driven chart picks
        if any(k in q for k in self.WATERFALL_KEYWORDS) and n_rows >= 2:
            return ChartSpec(
                type="waterfall",
                title=self._title_from_question(question) or "Movement",
                x=columns[0],
                y=[columns[1] if n_cols > 1 else "value"],
            )
        if any(k in q for k in self.FUNNEL_KEYWORDS) and n_cols >= 2:
            return ChartSpec(
                type="funnel",
                title=self._title_from_question(question) or "Conversion funnel",
                x=columns[0],
                y=[columns[1]],
            )
        if any(k in q for k in self.HEATMAP_KEYWORDS) and n_cols >= 3:
            return ChartSpec(
                type="heatmap",
                title=self._title_from_question(question) or "Heatmap",
                x=columns[0],
                y=[columns[1]],
                series=[{"value_col": columns[2], "name": columns[2]}],
            )
        if any(k in q for k in self.RADAR_KEYWORDS) and n_cols >= 3:
            return ChartSpec(
                type="radar",
                title=self._title_from_question(question) or "Comparison",
                x=columns[0],
                y=columns[1:],
            )
        if any(k in q for k in self.GAUGE_KEYWORDS) and n_rows == 1:
            return ChartSpec(
                type="gauge",
                title=self._title_from_question(question) or "Gauge",
                x=columns[0],
                y=[columns[1] if n_cols > 1 else columns[0]],
            )

        # Time series → line chart
        time_col = self._detect_time_column(columns, rows)
        if time_col:
            numeric_cols = self._detect_numeric_columns(columns, rows)
            y = numeric_cols[:3] or [c for c in columns if c != time_col][:1]
            return ChartSpec(
                type="line",
                title=self._title_from_question(question) or "Trend over time",
                x=time_col,
                y=y,
            )

        # Hierarchical (small categorical, large value) → treemap
        if (
            n_rows <= 50
            and self._has_categorical(columns, rows)
            and self._has_numeric(columns, rows)
        ):
            cat_col, num_col = self._pick_cat_and_num(columns, rows)
            if cat_col and num_col:
                if n_rows >= 8 and "share" not in q:
                    return ChartSpec(
                        type="treemap",
                        title=self._title_from_question(question) or f"{num_col} by {cat_col}",
                        x=cat_col,
                        y=[num_col],
                    )
                chart_type = "pie" if "share" in q or "percentage" in q or "proportion" in q else "bar"
                return ChartSpec(
                    type=chart_type,
                    title=self._title_from_question(question) or f"{num_col} by {cat_col}",
                    x=cat_col,
                    y=[num_col],
                )

        # Scatter: 2 numeric columns
        nums = self._detect_numeric_columns(columns, rows)
        if len(nums) >= 2 and n_rows > 5:
            return ChartSpec(
                type="scatter",
                title=self._title_from_question(question) or f"{nums[0]} vs {nums[1]}",
                x=nums[0],
                y=[nums[1]],
            )

        # Fallback: bar chart on the first two columns
        if n_cols >= 2:
            return ChartSpec(
                type="bar",
                title=self._title_from_question(question) or "Result",
                x=columns[0],
                y=[columns[1]],
            )
        return None

    # ----------------------------------------------------------- helpers
    @staticmethod
    def _detect_time_column(columns, rows) -> Optional[str]:
        for col in columns:
            name = col.lower()
            if any(k in name for k in ("date", "time", "timestamp", "month", "day", "_at")):
                return col
        return None

    @staticmethod
    def _detect_numeric_columns(columns, rows) -> List[str]:
        nums: list[str] = []
        for i, col in enumerate(columns):
            sample = [r[i] for r in rows[:5] if r and r[i] is not None]
            if not sample:
                continue
            try:
                _ = [float(v) for v in sample]
                nums.append(col)
            except (TypeError, ValueError):
                continue
        return nums

    @staticmethod
    def _has_categorical(columns, rows) -> bool:
        return any(not VisualizationEngine._is_numeric_col(i, rows) for i in range(len(columns)))

    @staticmethod
    def _has_numeric(columns, rows) -> bool:
        return any(VisualizationEngine._is_numeric_col(i, rows) for i in range(len(columns)))

    @staticmethod
    def _is_numeric_col(idx: int, rows) -> bool:
        sample = [r[idx] for r in rows[:5] if r and r[idx] is not None]
        if not sample:
            return False
        try:
            _ = [float(v) for v in sample]
            return True
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _pick_cat_and_num(columns, rows):
        cat = next((c for i, c in enumerate(columns) if not VisualizationEngine._is_numeric_col(i, rows)), None)
        num = next((c for i, c in enumerate(columns) if VisualizationEngine._is_numeric_col(i, rows)), None)
        return cat, num

    @staticmethod
    def _title_from_question(q: str) -> str:
        if not q:
            return ""
        return q.strip().rstrip("?.!").capitalize()[:80]
