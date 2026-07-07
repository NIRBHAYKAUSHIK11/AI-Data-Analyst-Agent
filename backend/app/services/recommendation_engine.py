"""Business recommendations: turns analytics into actionable bullets."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List

import structlog

from app.services.analytics_engine import AnalyticsReport
from app.services.llm_client import LLMClient

logger = structlog.get_logger(__name__)


@dataclass
class Recommendation:
    summary: str
    actions: List[str]
    risks: List[str]
    opportunities: List[str]


class RecommendationEngine:
    SYSTEM_PROMPT = """You are a senior business analyst. Given:
- The user's original question
- The SQL that was executed
- A summary of the result (stats, anomalies, trends)
- An analytics report

Return a JSON object with:
{
  "summary": "1-2 sentence executive summary",
  "actions": ["action 1", "action 2", "action 3"],
  "risks": ["risk 1", "risk 2"],
  "opportunities": ["opp 1", "opp 2"]
}

Be concrete, business-relevant, and avoid generic platitudes.
"""

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    async def recommend(
        self,
        question: str,
        sql: str,
        report: AnalyticsReport,
        row_count: int,
    ) -> Recommendation:
        # If the LLM isn't reachable, fall back to heuristic recs.
        try:
            response = await self.llm.chat(
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"Question: {question}\n\n"
                            f"SQL:\n```sql\n{sql}\n```\n\n"
                            f"Rows: {row_count}\n\n"
                            f"Stats: {self._dump_stats(report)}"
                        ),
                    }
                ],
                system=self.SYSTEM_PROMPT,
            )
            return self._parse(response.text)
        except Exception as exc:
            logger.warning("recs.heuristic_fallback", error=str(exc))
            return self._heuristic(report, question)

    # --------------------------------------------------- helpers
    @staticmethod
    def _dump_stats(report: AnalyticsReport) -> str:
        bits: List[str] = []
        for col, s in report.numeric_summary.items():
            mean = s.get("mean") or 0.0
            mx = s.get("max") or 0.0
            sd = s.get("std") or 0.0
            bits.append(f"{col}: mean={mean:.2f}, max={mx:.2f}, std={sd:.2f}")
        if report.trends:
            bits.append(
                "Trends: "
                + ", ".join(
                    f"{t['column']} {t['direction']} ({t['period_change_pct']}%)"
                    for t in report.trends
                )
            )
        if report.anomalies:
            bits.append(f"Anomalies: {len(report.anomalies)} outliers detected")
        if report.correlations:
            bits.append(
                "Correlations: "
                + ", ".join(
                    f"{c['a']}<->{c['b']}={c['correlation']:.2f}"
                    for c in report.correlations[:5]
                )
            )
        return "\n".join(bits) if bits else "(no numeric data)"

    @staticmethod
    def _parse(text: str) -> Recommendation:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in LLM response")
        obj = json.loads(match.group(0))
        return Recommendation(
            summary=(obj.get("summary") or "").strip(),
            actions=[a.strip() for a in obj.get("actions", []) if a and a.strip()],
            risks=[r.strip() for r in obj.get("risks", []) if r and r.strip()],
            opportunities=[
                o.strip() for o in obj.get("opportunities", []) if o and o.strip()
            ],
        )

    @staticmethod
    def _heuristic(report: AnalyticsReport, question: str) -> Recommendation:
        actions: List[str] = []
        risks: List[str] = []
        opps: List[str] = []

        # Trend-based actions
        for t in report.trends:
            change = t.get("period_change_pct") or 0.0
            col = t.get("column", "metric")
            if t["direction"] == "down" and change <= -5:
                actions.append(
                    f"Investigate the {change:.1f}% drop in {col} over the period. "
                    "Compare to prior baselines and segment by region or channel."
                )
                risks.append(f"Continued decline in {col} could compress margins.")
            elif t["direction"] == "up" and change >= 5:
                opps.append(
                    f"Reinforce what's driving the {change:.1f}% growth in {col}."
                )
                actions.append(
                    f"Reallocate budget to the channels/factors fueling {col}'s rise."
                )

        # Anomaly-based actions
        if report.anomalies:
            actions.append(
                f"Review the {len(report.anomalies)} anomalous points — they may "
                "indicate data-quality issues or genuine outliers worth investigating."
            )

        # Correlation-based suggestions
        for corr in report.correlations[:3]:
            actions.append(
                f"Strong correlation ({corr['correlation']:.2f}) between "
                f"{corr['a']} and {corr['b']} — use one to forecast the other."
            )

        # Numeric summary-based guidance
        for col, s in (report.numeric_summary or {}).items():
            mean = s.get("mean") or 0.0
            std = s.get("std") or 0.0
            if std and mean and abs(std / mean) > 1.0:
                actions.append(
                    f"{col} is highly variable (CV={std/mean:.2f}); consider cohort or "
                    "segmentation analysis to find the driver."
                )

        if not actions:
            actions.append(
                "Drill into the top contributors behind the result for next steps."
            )

        return Recommendation(
            summary=f"Analysis for: {question[:120]}",
            actions=actions[:5],
            risks=risks[:5],
            opportunities=opps[:5],
        )
