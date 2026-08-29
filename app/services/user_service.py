from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_token, verify_password
from app.models.user import User
from app.repositories.refresh_token_repo import RefreshTokenRepository
from app.repositories.user_repo import UserRepository
from app.schemas.user_schema import PasswordChange, PasswordReset, UserCreate, UserLogin


def _set_auth_cookies(response: JSONResponse, tokens: dict) -> JSONResponse:
    response.set_cookie(
        key="access_token",
        value=tokens["access_token"],
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        max_age=60 * settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        max_age=60 * 60 * 24 * settings.REFRESH_TOKEN_EXPIRE_DAYS,
        path="/",
    )
    return response


class UserService:
    @staticmethod
    async def register(user: UserCreate, session: AsyncSession) -> User:
        if await UserRepository.get_by_email(user.email, session):
            raise HTTPException(
                detail="Email already registered", status_code=status.HTTP_409_CONFLICT
            )
        return await UserRepository.create_user(user, session)

    @staticmethod
    async def login(user_login: UserLogin, session: AsyncSession) -> JSONResponse:
        user = await UserRepository.get_by_email(user_login.email, session)
        if not user or not verify_password(user_login.password, user.hashed_password):
            raise HTTPException(
                detail="Incorrect credentials",
                status_code=status.HTTP_403_FORBIDDEN,
                headers={"WWW-Authenticate": "Bearer"},
            )
        tokens = await RefreshTokenRepository.create_tokens(user, session)
        return _set_auth_cookies(JSONResponse({"message": "Login successful"}), tokens)

    @staticmethod
    async def refresh(request: Request, session: AsyncSession) -> JSONResponse:
        token = request.cookies.get("refresh_token")
        if not token:
            raise HTTPException(
                detail="Missing token", status_code=status.HTTP_401_UNAUTHORIZED
            )
        tokens = await RefreshTokenRepository.refresh_token(token, session)
        if not tokens:
            raise HTTPException(
                detail="Invalid token", status_code=status.HTTP_401_UNAUTHORIZED
            )
        return _set_auth_cookies(JSONResponse({"message": "Token refreshed"}), tokens)

    @staticmethod
    async def email_verification_token(user: User) -> dict:
        token = await RefreshTokenRepository.email_verification_token(user.id)
        return {"message": "Email verification token issued", "token": token}

    @staticmethod
    async def verify_email(token: str, session: AsyncSession) -> dict:
        payload = decode_token(token)
        if payload.get("type") != "email_verification":
            raise HTTPException(
                detail="Invalid token", status_code=status.HTTP_400_BAD_REQUEST
            )
        user = await UserRepository.verify_user(int(payload["sub"]), session)
        if not user:
            raise HTTPException(
                detail="User not found", status_code=status.HTTP_404_NOT_FOUND
            )
        return {"message": "Email verified"}

    @staticmethod
    async def change_password(
        data: PasswordChange, user: User, session: AsyncSession
    ) -> dict:
        if not verify_password(data.old_password, user.hashed_password):
            raise HTTPException(
                detail="Old password is incorrect",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        await UserRepository.change_password(data.new_password, user, session)
        await RefreshTokenRepository.revoke_all_tokens_for_user(user.id, session)
        return {"message": "Password changed"}

    @staticmethod
    async def password_reset_token(user: User) -> dict:
        token = await RefreshTokenRepository.password_reset_token(user.id)
        return {"message": "Password reset token issued", "token": token}

    @staticmethod
    async def reset_password(data: PasswordReset, session: AsyncSession) -> dict:
        payload = decode_token(data.token)
        if payload.get("type") != "reset_password":
            raise HTTPException(
                detail="Invalid token", status_code=status.HTTP_400_BAD_REQUEST
            )
        user = await UserRepository.get_by_id(int(payload["sub"]), session)
        if not user:
            raise HTTPException(
                detail="Invalid token", status_code=status.HTTP_400_BAD_REQUEST
            )
        await UserRepository.change_password(data.new_password, user, session)
        await RefreshTokenRepository.revoke_all_tokens_for_user(user.id, session)
        return {"message": "Password reset"}

    @staticmethod
    async def logout(request: Request, session: AsyncSession) -> JSONResponse:
        token = request.cookies.get("refresh_token")
        if token:
            await RefreshTokenRepository.revoke_token(token, session)
        response = JSONResponse({"message": "Logged out"})
        response.delete_cookie("access_token", path="/", domain=settings.COOKIE_DOMAIN)
        response.delete_cookie("refresh_token", path="/", domain=settings.COOKIE_DOMAIN)
        return response

    @staticmethod
    async def logout_all(user: User, session: AsyncSession) -> JSONResponse:
        await RefreshTokenRepository.revoke_all_tokens_for_user(user.id, session)
        response = JSONResponse({"message": "Logged out on all devices"})
        response.delete_cookie("access_token", path="/", domain=settings.COOKIE_DOMAIN)
        response.delete_cookie("refresh_token", path="/", domain=settings.COOKIE_DOMAIN)
        return response
