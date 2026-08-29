from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache_get
from app.core.config import settings
from app.core.security import decode_token
from app.core.session import AsyncSessionLocal
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.llm_schema import LLMProvider


async def get_session():
    async with AsyncSessionLocal() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(request: Request, session: SessionDep) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            detail="Missing token", status_code=status.HTTP_401_UNAUTHORIZED
        )
    payload = decode_token(token)
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            detail="Invalid token", status_code=status.HTTP_401_UNAUTHORIZED
        )
    user = await UserRepository.get_by_id(int(sub), session)
    if not user:
        raise HTTPException(
            detail="User not found", status_code=status.HTTP_401_UNAUTHORIZED
        )
    return user


async def get_current_active_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_active:
        raise HTTPException(
            detail="User is not active", status_code=status.HTTP_403_FORBIDDEN
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_active_user)]


def llm_session_key(user_id: int) -> str:
    return f"llm:{user_id}"


async def get_llm_context(user: CurrentUser) -> tuple[LLMProvider, str]:
    """Resolve the LLM provider + key for this request.

    Priority: the per-session key the user set via POST /session/llm (held in Redis,
    never persisted), then the server .env fallback for local development.
    """
    stored = await cache_get(llm_session_key(user.id))
    if stored and stored.get("api_key"):
        return LLMProvider(stored["provider"]), stored["api_key"]

    if settings.ANTHROPIC_API_KEY:
        return LLMProvider.claude, settings.ANTHROPIC_API_KEY
    if settings.OPENAI_API_KEY:
        return LLMProvider.openai, settings.OPENAI_API_KEY

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="No LLM API key for this session. Connect a provider key via POST /api/v1/session/llm.",
    )


LLMContext = Annotated[tuple[LLMProvider, str], Depends(get_llm_context)]
