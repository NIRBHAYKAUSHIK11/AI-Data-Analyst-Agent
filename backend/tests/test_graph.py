"""End-to-end smoke tests for the graph pipeline.

We mock the LLM so the test runs offline. The pipeline should still
discover the schema, generate valid SQL, validate it, and execute it.
"""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("LLM_PROVIDER", "openai")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("APP_ENV", "test")

from app.agents import graph as agent_graph  # noqa: E402
from app.agents.state import AgentState  # noqa: E402
from app.services.demo_data import bootstrap_all_demos  # noqa: E402


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text
        self.usage = None


class _FakeLLM:
    """Returns deterministic answers for SQL generation, repair and insight."""

    async def chat(self, messages, system=None, **kwargs):
        joined = " ".join(m["content"] for m in messages)
        if "Discovered schema" in joined or "### SCHEMA" in joined:
            return _FakeResponse(
                "Reasoning: sum revenue and order count.\n"
                "```sql\nSELECT SUM(unit_price) AS revenue, COUNT(*) AS orders "
                "FROM orders LIMIT 10000\n```"
            )
        if "FAILED SQL" in joined:
            return _FakeResponse(
                "```sql\nSELECT SUM(unit_price) AS revenue, COUNT(*) AS orders "
                "FROM orders LIMIT 10000\n```"
            )
        if "insight" in (system or "").lower():
            return _FakeResponse("Revenue is healthy across the dataset.")
        if "senior business analyst" in (system or "").lower():
            return _FakeResponse(
                '{"summary":"good","actions":["investigate"],"risks":[],"opportunities":[]}'
            )
        return _FakeResponse("ok")


@pytest.fixture(autouse=True)
def _patch(monkeypatch):
    """Inject a fake LLM into every module that imports LLMClient."""
    from app.services import llm_client, sql_generator, recommendation_engine
    from app.agents import nodes as agent_nodes

    def _factory():
        return _FakeLLM()

    monkeypatch.setattr(llm_client, "LLMClient", _factory)
    monkeypatch.setattr(sql_generator, "LLMClient", _factory)
    monkeypatch.setattr(recommendation_engine, "LLMClient", _factory)
    monkeypatch.setattr(agent_nodes, "LLMClient", _factory)


@pytest.mark.asyncio
async def test_graph_runs_end_to_end():
    await bootstrap_all_demos()
    state: AgentState = {
        "question": "total revenue and orders",
        "dataset_key": "demo_ecommerce",
        "history": [],
        "trace": [],
    }
    result = await agent_graph.graph.ainvoke(state)
    assert "error" not in result or result.get("error") is None
    assert result.get("columns")
    assert result.get("rows")
    assert result.get("insight")
    assert result.get("recommendations")