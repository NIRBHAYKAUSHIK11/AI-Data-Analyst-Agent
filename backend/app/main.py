"""AI Data Analyst Agent — FastAPI application root."""
from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.hardening import (
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
    SlowRequestLogMiddleware,
)
from app.core.logging import configure_logging
from app.core.rate_limiter import RateLimiter
from app.db.session import close_db, init_db
from app.services.cache import ResultCache
from app.services.connection_manager import ConnectionManager
from app.services.demo_data import bootstrap_all_demos
from app.observability.langsmith import configure_langsmith
from app.observability.otel import configure_otel, instrument_app

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and tear down application resources."""
    configure_logging(settings.log_level)
    configure_langsmith()
    logger.info("startup.begin", env=settings.app_env)

    await init_db()

    # Bring up shared singletons on app.state so middleware/dependencies
    # can rely on them without per-request construction.
    app.state.rate_limiter = RateLimiter()
    app.state.cache = ResultCache()

    # Demo datasets live as in-memory SQLite engines; bootstrap them eagerly
    # so the first request doesn't pay the latency.
    await bootstrap_all_demos()

    configure_otel(app)
    logger.info("startup.complete")

    yield

    await app.state.rate_limiter.close()
    await app.state.cache.close()
    await ConnectionManager.dispose_all()
    await close_db()
    logger.info("shutdown.complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Data Analyst Agent",
        version="1.1.0",
        description=(
            "Multi-agent analytics copilot: turn natural-language questions into "
            "SQL, charts, forecasts and business recommendations."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # NOTE: middleware order is reverse of registration — last added runs first.
    # We want: SecurityHeaders (outer) → RequestContext (bind id) → SlowLog →
    # CORS (innermost, on the actual handler).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time-ms"],
        max_age=600,
    )
    # TrustedHost is opt-in for production (set ALLOWED_HOSTS in env). Skipped
    # in development/test to avoid breaking the local dev server.
    if settings.app_env == "production" and settings.allowed_hosts_list:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.allowed_hosts_list,
        )
    app.add_middleware(SlowRequestLogMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.middleware("http")
    async def add_timing_header(request: Request, call_next):
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:  # pragma: no cover - generic safety net
            logger.exception(
                "unhandled_error", path=request.url.path, error=str(exc)
            )
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "error": str(exc)},
            )
        duration_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Process-Time-ms"] = str(duration_ms)
        return response

    @app.get("/health", tags=["meta"])
    async def health() -> dict:
        """Liveness probe — returns ok regardless of dependencies."""
        return {
            "status": "ok",
            "service": "ai-data-analyst-agent",
            "version": app.version,
        }

    @app.get("/health/ready", tags=["meta"])
    async def readiness() -> dict:
        """Readiness probe — checks downstream components.

        Redis is optional: when ``REDIS_URL`` is blank the limiter and cache
        fall open, so ``redis`` is reported as ``disabled`` rather than
        treated as a hard dependency failure.
        """
        checks: dict[str, str] = {}

        # --- Redis (optional dependency) ---------------------------------
        redis_state = "ok"
        if not settings.redis_url.strip():
            # Fail-open by design — no URL means no client was ever created.
            redis_state = "disabled"
        else:
            try:
                reachable = await app.state.rate_limiter.ping()
                redis_state = "ok" if reachable else "unreachable"
            except Exception as exc:  # pragma: no cover
                redis_state = f"error: {exc}"
        checks["redis"] = redis_state

        # --- Metadata DB (hard dependency) -------------------------------
        try:
            from app.db.session import SessionLocal
            from sqlalchemy import text

            async with SessionLocal() as session:
                await session.execute(text("SELECT 1"))
            checks["metadata_db"] = "ok"
        except Exception as exc:  # pragma: no cover
            checks["metadata_db"] = f"error: {exc}"

        # --- LLM provider (soft dependency) -------------------------------
        checks["llm"] = (
            "ok"
            if settings.openai_api_key or settings.anthropic_api_key
            else "no-key"
        )

        # Hard requirements: metadata DB must be ok, redis must be either ok
        # or explicitly disabled (not unreachable), and an LLM key is
        # expected in production.
        hard_failures: dict[str, str] = {}
        if checks["metadata_db"] != "ok":
            hard_failures["metadata_db"] = checks["metadata_db"]
        if checks["redis"] not in {"ok", "disabled"}:
            hard_failures["redis"] = checks["redis"]
        if settings.app_env == "production" and checks["llm"] != "ok":
            hard_failures["llm"] = checks["llm"]
        overall = "ok" if not hard_failures else "degraded"
        return {"status": overall, "checks": checks}

    instrument_app(app)
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
