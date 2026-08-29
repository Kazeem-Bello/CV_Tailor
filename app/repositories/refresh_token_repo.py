import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.core.utils import hash_refresh_token
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.user_repo import UserRepository


class RefreshTokenRepository:
    @classmethod
    async def create_tokens(
        cls, user: User, session: AsyncSession, session_id: str | None = None
    ) -> dict:
        access_token = create_access_token({"sub": str(user.id)})
        raw_refresh_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        refresh_token = RefreshToken(
            user_id=user.id,
            hashed_token=hash_refresh_token(raw_refresh_token),
            session_id=session_id or str(uuid4()),
            expires_at=expires_at,
        )
        session.add(refresh_token)
        await session.commit()
        await session.refresh(refresh_token)
        return {"access_token": access_token, "refresh_token": raw_refresh_token}

    @classmethod
    async def revoke_session(
        cls, session_id: str, session: AsyncSession, revoked_at: datetime
    ) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.session_id == session_id, RefreshToken.revoked.is_(False))
            .values(revoked=True, revoked_at=revoked_at)
            .execution_options(synchronize_session=False)
        )
        await session.execute(stmt)

    @classmethod
    async def refresh_token(cls, token: str, session: AsyncSession) -> dict | None:
        stmt = select(RefreshToken).where(
            RefreshToken.hashed_token == hash_refresh_token(token)
        )
        result = await session.scalars(stmt)
        refresh_token = result.first()
        if not refresh_token:
            return None

        if refresh_token.revoked:
            await cls.revoke_session(
                refresh_token.session_id, session, revoked_at=datetime.now(timezone.utc)
            )
            await session.commit()
            raise HTTPException(
                detail="Refresh token reuse detected. Please log in again.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        expire_at = refresh_token.expires_at
        if expire_at is None or expire_at <= datetime.now(timezone.utc):
            await cls.revoke_session(
                refresh_token.session_id, session, revoked_at=datetime.now(timezone.utc)
            )
            await session.commit()
            raise HTTPException(
                detail="Refresh token expired. Please log in again.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = await UserRepository.get_by_id(refresh_token.user_id, session)
        if not user:
            return None

        await cls.revoke_token(token, session)
        new_tokens = await cls.create_tokens(
            user, session, session_id=refresh_token.session_id
        )
        return new_tokens

    @staticmethod
    async def email_verification_token(user_id: int) -> str:
        return create_access_token(
            {"sub": str(user_id), "type": "email_verification"},
            timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOUR),
        )

    @staticmethod
    async def password_reset_token(user_id: int) -> str:
        return create_access_token(
            {"sub": str(user_id), "type": "reset_password"},
            timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
        )

    @classmethod
    async def revoke_token(cls, token: str, session: AsyncSession):
        stmt = select(RefreshToken).where(
            RefreshToken.hashed_token == hash_refresh_token(token)
        )
        result = await session.scalars(stmt)
        refresh_token = result.first()
        if refresh_token:
            await cls.revoke_session(
                refresh_token.session_id, session, revoked_at=datetime.now(timezone.utc)
            )
        await session.commit()
        return refresh_token

    @staticmethod
    async def revoke_all_tokens_for_user(user_id: int, session: AsyncSession):
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
            .values(revoked=True, revoked_at=datetime.now(timezone.utc))
            .execution_options(synchronize_session=False)
        )
        result = await session.execute(stmt)
        await session.commit()
        return result
