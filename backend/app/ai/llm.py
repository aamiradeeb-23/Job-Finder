"""LLM provider factory (OpenAI + Ollama via LangChain)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMConfigurationError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="llm_config_error", status_code=503)


def build_chat_model(settings: Settings | None = None) -> BaseChatModel:
    """Create a LangChain chat model for the configured provider."""
    settings = settings or get_settings()
    if settings.llm_provider == "openai":
        if not settings.openai_api_key:
            raise LLMConfigurationError(
                "OPENAI_API_KEY is required when LLM_PROVIDER=openai"
            )
        from langchain_openai import ChatOpenAI

        logger.info("using OpenAI chat model=%s", settings.openai_model)
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=0.3,
            max_tokens=4096,
        )

    if settings.llm_provider == "ollama":
        from langchain_ollama import ChatOllama

        logger.info(
            "using Ollama chat model=%s base=%s",
            settings.ollama_model,
            settings.ollama_base_url,
        )
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.3,
        )

    raise LLMConfigurationError(f"Unsupported LLM provider: {settings.llm_provider}")


@lru_cache
def get_chat_model() -> BaseChatModel:
    return build_chat_model()


def clear_llm_cache() -> None:
    get_chat_model.cache_clear()


async def ainvoke_json(model: BaseChatModel, prompt: str) -> dict[str, Any]:
    """Invoke LLM and parse a JSON object from the response."""
    import json
    import re

    response = await model.ainvoke(prompt)
    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    text = str(content).strip()
    # Strip markdown fences if present
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        # Attempt to extract first JSON object
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            raise AppError(
                "LLM returned non-JSON response",
                code="llm_parse_error",
                status_code=502,
                details={"raw": text[:500]},
            ) from exc
        data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise AppError(
            "LLM JSON payload must be an object",
            code="llm_parse_error",
            status_code=502,
        )
    return data
