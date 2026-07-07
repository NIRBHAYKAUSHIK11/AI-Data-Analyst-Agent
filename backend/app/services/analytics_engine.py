"""Lightweight analytics on top of an executed query result.

Computes summary statistics, detects anomalies (z-score), and surfaces
trend information that the Insight / Recommendation agents consume.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class ColumnStats:
    name: str
    type: str
    nulls: int
    unique: int
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    top_values: Optional[List[Dict[str, Any]]] = None


@dataclass
class AnalyticsReport:
    row_count: int
    columns: List[ColumnStats]
    numeric_summary: Dict[str, Dict[str, Optional[float]]] = field(default_factory=dict)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    trends: List[Dict[str, Any]] = field(default_factory=list)
    correlations: List[Dict[str, Any]] = field(default_factory=list)
    time_column: Optional[str] = None
    value_columns: List[str] = field(default_factory=list)


def _coerce_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


_TIME_HINTS = ("date", "time", "timestamp", "month", "day", "year", "_at", "week")


def _detect_time_column(columns: List[str], rows: List[List[Any]]) -> Optional[str]:
    """Pick the most likely time column by name, then by value shape."""
    # 1) by name
    for col in columns:
        if any(h in col.lower() for h in _TIME_HINTS):
            return col
    # 2) by parseable datetime
    for i, col in enumerate(columns):
        sample = [r[i] for r in rows[:5] if r and r[i] is not None]
        if not sample:
            continue
        try:
            pd.to_datetime(sample, errors="raise")
            return col
        except Exception:
            continue
    return None


class AnalyticsEngine:
    """Compute descriptive stats, anomalies, trends and correlations."""

    Z_THRESHOLD = 1.5

    def analyze(
        self,
        columns: List[str],
        rows: List[List[Any]],
        time_column: Optional[str] = None,
        value_columns: Optional[List[str]] = None,
    ) -> AnalyticsReport:
        if not columns or not rows:
            return AnalyticsReport(row_count=0, columns=[])

        df = pd.DataFrame(rows, columns=columns)
        report = AnalyticsReport(row_count=len(df), columns=[])

        # Per-column stats
        for col in columns:
            s = df[col]
            nulls = int(s.isna().sum())
            unique = int(s.nunique(dropna=True))
            cs = ColumnStats(name=col, type=str(s.dtype), nulls=nulls, unique=unique)

            if pd.api.types.is_numeric_dtype(s):
                nums = _coerce_numeric(s).dropna()
                if not nums.empty:
                    cs.min = float(nums.min())
                    cs.max = float(nums.max())
                    cs.mean = float(nums.mean())
                    cs.median = float(nums.median())
                    cs.std = float(nums.std()) if len(nums) > 1 else 0.0
                    report.numeric_summary[col] = {
                        "min": cs.min,
                        "max": cs.max,
                        "mean": cs.mean,
                        "median": cs.median,
                        "std": cs.std,
                    }
            else:
                top = s.dropna().astype(str).value_counts().head(5)
                cs.top_values = [{"value": k, "count": int(v)} for k, v in top.items()]
            report.columns.append(cs)

        # Anomalies via z-score on numeric columns
        for col, summary in report.numeric_summary.items():
            std = summary["std"] or 0.0
            mean = summary["mean"] or 0.0
            if std <= 0:
                continue
            values = _coerce_numeric(df[col]).fillna(mean)
            z = (values - mean) / std
            outlier_idx = z.abs() > self.Z_THRESHOLD
            for i in df.index[outlier_idx][:10]:
                report.anomalies.append(
                    {
                        "row_index": int(i),
                        "column": col,
                        "value": float(values.loc[i]),
                        "z_score": float(z.loc[i]),
                    }
                )

        # Auto-detect or honour an explicit time column for trend analysis
        report.time_column = time_column or _detect_time_column(columns, rows)
        report.value_columns = value_columns or [
            c for c in report.numeric_summary.keys() if c != report.time_column
        ]
        if report.time_column and report.time_column in df.columns:
            try:
                ts = pd.to_datetime(df[report.time_column], errors="coerce")
            except Exception:
                ts = None
            if ts is not None:
                df_t = df.assign(_ts=ts).dropna(subset=["_ts"]).sort_values("_ts")
                for col in report.value_columns:
                    if col not in df_t.columns:
                        continue
                    series = (
                        df_t.groupby(df_t["_ts"].dt.to_period("D"))[col]
                        .sum()
                        .reset_index()
                        .sort_values("_ts")
                    )
                    if len(series) >= 4:
                        xs = np.arange(len(series))
                        ys = series[col].astype(float).values
                        # If the entire series is constant, skip trend calc.
                        if np.ptp(ys) == 0:
                            continue
                        slope, intercept = np.polyfit(xs, ys, 1)
                        direction = "up" if slope > 0 else "down"
                        # Guard against divide-by-zero on the first value.
                        first = float(ys[0])
                        last = float(ys[-1])
                        if first == 0 or math.isnan(first) or math.isinf(first):
                            change = 0.0
                        else:
                            change = float((last - first) / abs(first) * 100)
                        report.trends.append(
                            {
                                "column": col,
                                "slope_per_period": float(slope),
                                "direction": direction,
                                "period_change_pct": round(change, 2),
                                "first_value": first,
                                "last_value": last,
                            }
                        )

        # Pairwise correlations between numeric columns
        if len(report.numeric_summary) >= 2:
            num_df = df[list(report.numeric_summary.keys())].apply(_coerce_numeric)
            try:
                corr = num_df.corr().abs()
                seen = set()
                for a in corr.columns:
                    for b in corr.columns:
                        if a == b:
                            continue
                        key = tuple(sorted([a, b]))
                        if key in seen:
                            continue
                        seen.add(key)
                        v = float(corr.loc[a, b])
                        if v >= 0.7 and not math.isnan(v):
                            report.correlations.append(
                                {
                                    "a": a,
                                    "b": b,
                                    "correlation": round(v, 3),
                                }
                            )
            except Exception:
                pass

        return report
