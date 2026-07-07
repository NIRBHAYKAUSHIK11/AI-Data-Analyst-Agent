"""LangGraph node implementations.

The flow is intentionally explicit:

    discover_schema → generate_sql → validate_sql
        → [repair_sql if invalid] → execute_sql
        → analyze_results → choose_chart
        → generate_insight → generate_recommendations
        → log_run → END
"""
from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import structlog

from app.agents.state import AgentState
from app.observability.metrics import QUERY_LATENCY
from app.services.analytics_engine import AnalyticsEngine
from app.services.connection_manager import ConnectionManager
from app.services.llm_client import LLMClient
from app.services.query_executor import QueryExecutor
from app.services.recommendation_engine import RecommendationEngine
from app.services.schema_service import SchemaService
from app.services.sql_generator import SQLGenerator
from app.services.sql_validator import SQLValidator
from app.services.visualization_engine import VisualizationEngine

logger = structlog.get_logger(__name__)


# ------------------------------------------------------------ helpers
async def _emit(state: AgentState, event: str, data: Any) -> None:
    streamer = state.get("streamer")
    if streamer is None:
        return
    try:
        await streamer(event, data)
    except Exception:  # pragma: no cover
        # Never let a streamer error abort the pipeline.
        logger.debug("streamer.error", event=event)


def _append_trace(state: AgentState, node: str, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    trace = list(state.get("trace") or [])
    trace.append({"node": node, "ts": time.time(), **payload})
    return trace


# 1. Schema discovery ----------------------------------------------------
async def discover_schema(state: AgentState) -> AgentState:
    await _emit(state, "status", "Discovering schema…")
    svc = SchemaService()
    schema = await svc.describe(state["dataset_key"])
    prompt = svc.to_prompt(schema)
    return {
        **state,
        "schema": schema,
        "schema_prompt": prompt,
        "trace": _append_trace(state, "discover_schema", {"tables": len(schema.get("tables", []))}),
    }


# 2. SQL generation ------------------------------------------------------
async def generate_sql(state: AgentState) -> AgentState:
    await _emit(state, "status", "Generating SQL…")
    validator = SQLValidator(state["schema"])
    gen = SQLGenerator()
    result = await gen.generate(
        question=state["question"],
        schema_prompt=state["schema_prompt"],
        validator=validator,
        history=state.get("history", []),
    )
    return {
        **state,
        "sql": result.validation.sql,
        "sql_reasoning": result.reasoning,
        "validation_issues": result.validation.issues,
        "trace": _append_trace(
            state,
            "generate_sql",
            {"attempts": result.attempts, "valid": result.validation.is_valid},
        ),
    }


# 3. SQL validation (dedicated node) ------------------------------------
async def validate_sql(state: AgentState) -> AgentState:
    """Run validation explicitly. Acts as a gate before execution."""
    if state.get("error"):
        return state
    await _emit(state, "status", "Validating SQL…")
    validator = SQLValidator(state["schema"])
    validation = validator.validate(state.get("sql", ""))
    issues = validation.issues
    return {
        **state,
        "sql": validation.sql,
        "validation_issues": issues,
        "trace": _append_trace(
            state,
            "validate_sql",
            {"issues": issues, "complexity": validation.estimated_complexity},
        ),
    }


# 4. Repair node — fed back into generate_sql via a conditional edge ---
async def repair_sql(state: AgentState) -> AgentState:
    """Ask the LLM to fix the SQL given validator feedback."""
    issues = state.get("validation_issues", [])
    if not issues:
        return state
    retries = int(state.get("retries", 0)) + 1
    if retries > 2:
        return {**state, "error": "SQL could not be repaired after retries"}
    await _emit(state, "status", f"Repairing SQL (attempt {retries})…")
    llm = LLMClient()
    sys_prompt = (
        "You fix SQL queries that fail an identifier allow-list and safety check. "
        "Use only SELECT / WITH statements. Reply with a single ```sql fenced block."
    )
    user_prompt = (
        f"### ORIGINAL QUESTION\n{state['question']}\n\n"
        f"### FAILED SQL\n```sql\n{state.get('sql', '')}\n```\n\n"
        f"### VALIDATION ISSUES\n" + "\n".join(f"- {i}" for i in issues)
    )
    try:
        resp = await llm.chat(
            messages=[{"role": "user", "content": user_prompt}], system=sys_prompt, temperature=0.0
        )
        # Naive extraction of a SQL block.
        text = resp.text
        sql_block = text.split("```sql", 1)[-1].split("```", 1)[0].strip()
        return {
            **state,
            "sql": sql_block,
            "retries": retries,
            "trace": _append_trace(state, "repair_sql", {"attempt": retries}),
        }
    except Exception as exc:  # pragma: no cover
        logger.warning("repair.failed", error=str(exc))
        return {**state, "error": "SQL repair failed", "retries": retries}


def route_after_validation(state: AgentState) -> str:
    if state.get("error"):
        return "log_run"
    if state.get("validation_issues"):
        return "repair_sql"
    return "execute_sql"


# 5. Execute -------------------------------------------------------------
async def execute_sql(state: AgentState) -> AgentState:
    await _emit(state, "status", "Executing query…")
    schema = state["schema"]
    validator = SQLValidator(schema)
    validation = validator.validate(state["sql"])
    if not validation.is_valid:
        return {
            **state,
            "error": f"SQL validation failed: {validation.issues}",
            "columns": [],
            "rows": [],
            "row_count": 0,
        }
    executor = QueryExecutor()
    try:
        result = await executor.run(state["dataset_key"], validation)
        return {
            **state,
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
            "duration_ms": result.duration_ms,
            "trace": _append_trace(
                state,
                "execute_sql",
                {"rows": result.row_count, "duration_ms": result.duration_ms, "cached": result.cached},
            ),
        }
    except Exception as exc:
        logger.exception("execute.failed", error=str(exc))
        return {
            **state,
            "error": str(exc),
            "columns": [],
            "rows": [],
            "row_count": 0,
            "trace": _append_trace(state, "execute_sql", {"error": str(exc)}),
        }


# 6. Analytics -----------------------------------------------------------
async def analyze_results(state: AgentState) -> AgentState:
    if not state.get("rows"):
        return {**state, "analytics": {}}
    await _emit(state, "status", "Analyzing results…")
    engine = AnalyticsEngine()
    report = engine.analyze(state["columns"], state["rows"])
    return {
        **state,
        "analytics": report.__dict__,
        "trace": _append_trace(
            state,
            "analyze_results",
            {
                "trends": len(report.trends),
                "anomalies": len(report.anomalies),
                "correlations": len(report.correlations),
            },
        ),
    }


# 7. Visualization -------------------------------------------------------
async def choose_chart(state: AgentState) -> AgentState:
    await _emit(state, "status", "Choosing visualization…")
    viz = VisualizationEngine()
    spec = viz.choose(
        state.get("columns", []),
        state.get("rows", []),
        state["question"],
        analytics=state.get("analytics", {}),
    )
    return {
        **state,
        "chart": spec.__dict__ if spec else None,
        "trace": _append_trace(state, "choose_chart", {"chart_type": (spec.type if spec else None)}),
    }


# 8. Insight -------------------------------------------------------------
async def generate_insight(state: AgentState) -> AgentState:
    if not state.get("rows"):
        return {**state, "insight": "No data was returned for this question."}
    await _emit(state, "status", "Generating insight…")
    llm = LLMClient()
    sys_prompt = (
        "You are a sharp data analyst. Summarize the result of a user's question "
        "in 2-4 sentences of plain English. Be specific with numbers."
    )
    user_prompt = (
        f"Question: {state['question']}\n"
        f"SQL: ```sql\n{state['sql']}\n```\n"
        f"Row count: {state['row_count']}\n"
        f"First 10 rows: {json.dumps(state['rows'][:10], default=str)[:1500]}\n"
        f"Numeric summary: {json.dumps(state.get('analytics', {}).get('numeric_summary', {}), default=str)[:1000]}\n"
        f"Trends: {json.dumps(state.get('analytics', {}).get('trends', []), default=str)[:800]}\n"
    )
    try:
        resp = await llm.chat(messages=[{"role": "user", "content": user_prompt}], system=sys_prompt)
        return {
            **state,
            "insight": resp.text.strip(),
            "trace": _append_trace(state, "generate_insight", {"tokens": (resp.usage or {}).get("total_tokens") if resp.usage else None}),
        }
    except Exception as exc:
        logger.warning("insight.fallback", error=str(exc))
        return {
            **state,
            "insight": "Trends and distributions were analyzed from the data.",
            "trace": _append_trace(state, "generate_insight", {"fallback": True, "error": str(exc)}),
        }


# 9. Recommendations -----------------------------------------------------
async def generate_recommendations(state: AgentState) -> AgentState:
    if not state.get("analytics"):
        return {**state, "recommendations": {}}
    from app.services.analytics_engine import AnalyticsReport

    await _emit(state, "status", "Generating recommendations…")
    report = AnalyticsReport(**state["analytics"])
    engine = RecommendationEngine()
    rec = await engine.recommend(
        question=state["question"],
        sql=state["sql"],
        report=report,
        row_count=state["row_count"],
    )
    return {
        **state,
        "recommendations": rec.__dict__,
        "trace": _append_trace(
            state, "generate_recommendations", {"actions": len(rec.actions)}
        ),
    }


# 10. Logging ------------------------------------------------------------
async def log_run(state: AgentState) -> AgentState:
    """Persist an AgentRun row. Failure here never aborts the user response."""
    try:
        from app.db.models import AgentRun
        from app.db.session import SessionLocal

        async with SessionLocal() as session:
            run = AgentRun(
                conversation_id=state.get("conversation_id"),
                user_id=state.get("user_id"),
                dataset_id=None,  # The caller is responsible for the dataset mapping.
                question=state.get("question", "")[:2000],
                final_sql=state.get("sql"),
                status="error" if state.get("error") else "ok",
                duration_ms=int(state.get("duration_ms") or 0),
                trace=state.get("trace") or [],
            )
            session.add(run)
            await session.commit()
    except Exception as exc:  # pragma: no cover
        logger.warning("agent_run.log_failed", error=str(exc))
    return state