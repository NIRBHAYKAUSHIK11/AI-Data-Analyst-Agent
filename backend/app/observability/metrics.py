"""Prometheus metrics singletons used across the codebase."""
from __future__ import annotations

try:  # pragma: no cover
    from prometheus_client import Counter, Histogram

    QUERIES_TOTAL = Counter(
        "analyst_queries_total",
        "Total natural-language queries processed",
        ["status"],
    )
    QUERY_LATENCY = Histogram(
        "analyst_query_latency_seconds",
        "End-to-end pipeline latency",
        buckets=(0.25, 0.5, 1, 2, 4, 8, 15, 30, 60),
    )
    SQL_VALIDATION_FAILURES = Counter(
        "analyst_sql_validation_failures_total",
        "SQL queries rejected by the validator",
        ["reason"],
    )
    LLM_TOKENS = Counter(
        "analyst_llm_tokens_total",
        "LLM token usage",
        ["provider", "model", "direction"],
    )
except Exception:  # pragma: no cover
    # Fallback stubs so unit tests that don't pull prometheus_client still pass.
    class _Stub:
        def labels(self, **_kw):  # noqa: ANN001
            return self

        def inc(self, *_a, **_kw):  # noqa: ANN001
            return None

        def observe(self, *_a, **_kw):  # noqa: ANN001
            return None

        def time(self):  # noqa: ANN001
            return _NullTimer()

        def __enter__(self):  # noqa: ANN001
            return self

        def __exit__(self, *_a):  # noqa: ANN001
            return False

    class _NullTimer:
        def __enter__(self):  # noqa: ANN001
            return self

        def __exit__(self, *_a):  # noqa: ANN001
            return False

    QUERIES_TOTAL = _Stub()
    QUERY_LATENCY = _Stub()
    SQL_VALIDATION_FAILURES = _Stub()
    LLM_TOKENS = _Stub()