"""Pytest fixtures for the AI Data Analyst Agent tests."""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import pytest

# Make sure `app` and `database` are importable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("LLM_PROVIDER", "openai")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("APP_ENV", "development")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
