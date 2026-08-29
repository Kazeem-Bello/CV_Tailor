from fastapi import APIRouter, Request

from app.core.deps import CurrentUser, SessionDep
from app.schemas.user_schema import (
    PasswordChange,
    PasswordReset,
    UserCreate,
    UserLogin,
    UserPublic,
)
from app.services.user_service import UserService

router = APIRouter()


@router.post("/register", response_model=UserPublic, status_code=201)
async def register(user: UserCreate, session: SessionDep):
    return await UserService.register(user, session)


@router.post("/login")
async def login(user_login: UserLogin, session: SessionDep):
    return await UserService.login(user_login, session)


@router.get("/me", response_model=UserPublic)
async def me(user: CurrentUser):
    return user


@router.post("/refresh-token")
async def refresh_token(request: Request, session: SessionDep):
    return await UserService.refresh(request, session)


@router.post("/send-verification-email-token")
async def send_verification_email_token(user: CurrentUser):
    return await UserService.email_verification_token(user)


@router.post("/verify-email")
async def verify_email(token: str, session: SessionDep):
    return await UserService.verify_email(token, session)


@router.post("/change-password")
async def change_password(data: PasswordChange, user: CurrentUser, session: SessionDep):
    return await UserService.change_password(data, user, session)


@router.post("/reset-password-token")
async def reset_password_token(user: CurrentUser):
    return await UserService.password_reset_token(user)


@router.post("/reset-password")
async def reset_password(data: PasswordReset, session: SessionDep):
    return await UserService.reset_password(data, session)


@router.post("/logout")
async def logout(request: Request, session: SessionDep):
    return await UserService.logout(request, session)


@router.post("/logout-all")
async def logout_all(user: CurrentUser, session: SessionDep):
    return await UserService.logout_all(user, session)
