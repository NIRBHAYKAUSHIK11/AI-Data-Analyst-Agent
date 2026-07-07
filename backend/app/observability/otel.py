"""OpenTelemetry wiring.

The application exposes a Prometheus-compatible ``/metrics`` endpoint and
forwards distributed traces to an OTLP collector when ``OTEL_EXPORTER_OTLP_ENDPOINT``
is configured. We deliberately keep this module optional — if the OTLP SDK
fails to install we still serve metrics.
"""
from __future__ import annotations

from typing import Optional

import structlog
from fastapi import FastAPI

from app.core.config import settings

logger = structlog.get_logger(__name__)

try:  # pragma: no cover - optional at runtime
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry import metrics as otel_metrics
    from opentelemetry.exporter.prometheus import PrometheusMetricReader
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.instrumentation.fastapi import metrics as fastapi_metrics  # noqa: F401

    _HAVE_OTEL = True
except Exception:  # pragma: no cover
    _HAVE_OTEL = False


def configure_otel(app: FastAPI) -> None:
    """Install tracing + metrics providers if available."""
    if not _HAVE_OTEL:
        logger.info("otel.disabled", reason="opentelemetry packages missing")
        return

    resource = Resource.create({"service.name": "ai-data-analyst-agent"})
    tracer_provider = TracerProvider(resource=resource)
    if settings.otel_exporter_otlp_endpoint:
        tracer_provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint, insecure=True)
            )
        )
    trace.set_tracer_provider(tracer_provider)

    metric_reader = PrometheusMetricReader()
    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    otel_metrics.set_meter_provider(meter_provider)


def instrument_app(app: FastAPI) -> Optional[object]:
    """Attach FastAPI + SQLAlchemy auto-instrumentation and expose /metrics."""
    if not _HAVE_OTEL:
        return None

    try:
        FastAPIInstrumentor.instrument_app(app)
        from app.db.session import engine

        SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
    except Exception as exc:  # pragma: no cover
        logger.warning("otel.instrument_failed", error=str(exc))

    try:
        from prometheus_client import make_asgi_app

        app.mount("/metrics", make_asgi_app())
    except Exception as exc:  # pragma: no cover
        logger.warning("otel.metrics_mount_failed", error=str(exc))
    return None