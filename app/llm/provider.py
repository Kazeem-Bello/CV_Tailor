from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI



from app.core.config import settings
from app.schemas.llm_schema import LLMProvider


def build_chat_model(
    provider: LLMProvider,
    api_key: str,
    *,
    temperature: float = 0.2,
    max_tokens: int = 8000,
) -> BaseChatModel:
    """Construct a LangChain chat model for the requested provider.

    ``langchain-anthropic`` / ``langchain-openai`` wrap the official provider SDKs.
    The key comes from the caller (per-session, resolved in ``deps.get_llm_context``)
    and is never persisted.
    """
    timeout = settings.LLM_REQUEST_TIMEOUT_SECONDS

    if provider is LLMProvider.claude:

        return ChatAnthropic(
            model=settings.CLAUDE_MODEL,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=2,
        )


    return ChatOpenAI(
        model=settings.OPENAI_MODEL,
        api_key=api_key,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout,
        max_retries=2,
    )


def model_name(provider: LLMProvider) -> str:
    return settings.CLAUDE_MODEL if provider is LLMProvider.claude else settings.OPENAI_MODEL
