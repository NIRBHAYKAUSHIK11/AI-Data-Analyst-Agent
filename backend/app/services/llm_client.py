"""Unified LLM client: OpenAI, Anthropic, or Ollama.

The rest of the codebase should depend on `LLMClient` instead of importing a
specific provider. This keeps swapping models a one-line config change.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import structlog

from app.core.circuit_breaker import CircuitBreakerOpen, get_breaker
from app.core.config import settings

logger = structlog.get_logger(__name__)


@dataclass
class LLMResponse:
    text: str
    model: str
    provider: str
    usage: Optional[Dict[str, int]] = None


class LLMClient:
    """Provider-agnostic chat client. Uses LangChain under the hood for tool use."""

    def __init__(self) -> None:
        self._chat = self._build_chat()
        # Single breaker shared across primary + fallback for the same logical
        # upstream. The breaker is keyed on the configured model name so a
        # different model in production gets its own trip state.
        self._breaker = get_breaker(
            f"llm:{settings.llm_provider}:{settings.llm_model}",
            failure_threshold=5,
            cooldown_seconds=30.0,
        )

    def _build_chat(self):
        provider = settings.llm_provider
        if provider == "openai":
            from langchain_openai import ChatOpenAI

            # `OPENAI_API_BASE` env var is honored by the raw openai SDK but
            # not by `langchain_openai.ChatOpenAI` — it has to be passed as
            # `base_url` here. This is what lets us route through OpenRouter
            # (and any other OpenAI-compatible endpoint) without forking the
            # provider path.
            base_url = (
                settings.openai_api_base
                or os.getenv("OPENAI_API_BASE")
                or None
            )
            return ChatOpenAI(
                model=settings.llm_model,
                api_key=settings.openai_api_key or os.getenv("OPENAI_API_KEY"),
                base_url=base_url,
                temperature=0.1,
            )
        if provider == "anthropic":
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(
                model=settings.llm_fallback_model or "claude-3-5-sonnet-latest",
                api_key=settings.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY"),
                temperature=0.1,
            )
        if provider == "ollama":
            from langchain_community.chat_models import ChatOllama

            return ChatOllama(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                temperature=0.1,
            )
        if provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                model=settings.llm_model,
                google_api_key=settings.google_api_key or os.getenv("GOOGLE_API_KEY"),
                temperature=0.1,
            )
        raise ValueError(f"Unknown LLM provider: {provider}")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        from langchain_core.messages import HumanMessage, SystemMessage

        lc_messages: List[Any] = []
        if system:
            lc_messages.append(SystemMessage(content=system))
        for m in messages:
            if m["role"] == "user":
                lc_messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                from langchain_core.messages import AIMessage

                lc_messages.append(AIMessage(content=m["content"]))

        kwargs: Dict[str, Any] = {}
        if temperature is not None:
            kwargs["temperature"] = temperature
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        async def _invoke() -> Any:
            return await self._chat.ainvoke(lc_messages, **kwargs)

        try:
            response = await self._breaker.call(_invoke)
        except CircuitBreakerOpen as exc:
            logger.warning("llm.breaker_open", error=str(exc))
            raise
        except Exception as exc:
            logger.error("llm.error", error=str(exc))
            # Fallback: if the primary provider fails, try the configured fallback.
            anthropic_key = settings.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY")
            if settings.llm_fallback_model and settings.llm_provider != "anthropic" and anthropic_key:
                from langchain_anthropic import ChatAnthropic

                self._chat = ChatAnthropic(
                    model=settings.llm_fallback_model,
                    api_key=anthropic_key,
                    temperature=0.1,
                )
                # Reset breaker so the fallback path can run.
                self._breaker._state.failures = 0
                self._breaker._state.opened_at = 0.0
                response = await self._chat.ainvoke(lc_messages, **kwargs)
            else:
                raise

        return LLMResponse(
            text=response.content if isinstance(response.content, str) else str(response.content),
            model=getattr(response, "response_metadata", {}).get("model_name", settings.llm_model),
            provider=settings.llm_provider,
            usage=getattr(response, "response_metadata", {}).get("token_usage"),
        )
