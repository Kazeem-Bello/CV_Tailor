from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hashed_password
from app.models.user import User
from app.schemas.user_schema import UserCreate


class UserRepository:
    @staticmethod
    async def create_user(user: UserCreate, session: AsyncSession) -> User:
        new_user = User(
            full_name=user.full_name,
            email=user.email.lower(),
            hashed_password=hashed_password(user.password),
        )
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        return new_user

    @staticmethod
    async def get_by_email(email: str, session: AsyncSession) -> User | None:
        result = await session.scalars(select(User).where(User.email == email.lower()))
        return result.first()

    @staticmethod
    async def get_by_id(user_id: int, session: AsyncSession) -> User | None:
        result = await session.scalars(select(User).where(User.id == user_id))
        return result.first()

    @staticmethod
    async def verify_user(user_id: int, session: AsyncSession) -> User | None:
        user = await UserRepository.get_by_id(user_id, session)
        if user:
            user.is_verified = True
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user

    @staticmethod
    async def change_password(new_password: str, user: User, session: AsyncSession) -> User:
        user.hashed_password = hashed_password(new_password)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user
