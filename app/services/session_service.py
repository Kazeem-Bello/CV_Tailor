from app.core.cache import cache_delete, cache_get, cache_set
from app.core.config import settings
from app.core.deps import llm_session_key
from app.schemas.llm_schema import LLMCredentialIn, LLMCredentialStatus, LLMProvider


class SessionService:
    """Per-session LLM provider credentials. Held in Redis with a TTL, never in Postgres."""

    @staticmethod
    async def set_credential(user_id: int, data: LLMCredentialIn) -> LLMCredentialStatus:
        await cache_set(
            llm_session_key(user_id),
            {"provider": data.provider.value, "api_key": data.api_key},
            ttl=settings.LLM_SESSION_TTL_MINUTES * 60,
        )
        return LLMCredentialStatus(provider=data.provider, connected=True, source="session")

    @staticmethod
    async def get_status(user_id: int) -> LLMCredentialStatus:
        stored = await cache_get(llm_session_key(user_id))
        if stored and stored.get("api_key"):
            return LLMCredentialStatus(
                provider=LLMProvider(stored["provider"]), connected=True, source="session"
            )
        if settings.ANTHROPIC_API_KEY:
            return LLMCredentialStatus(
                provider=LLMProvider.claude, connected=True, source="env"
            )
        if settings.OPENAI_API_KEY:
            return LLMCredentialStatus(
                provider=LLMProvider.openai, connected=True, source="env"
            )
        return LLMCredentialStatus(provider=None, connected=False, source="none")

    @staticmethod
    async def clear_credential(user_id: int) -> LLMCredentialStatus:
        await cache_delete(llm_session_key(user_id))
        return await SessionService.get_status(user_id)
