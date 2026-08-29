from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.application import Application
from app.schemas.application_schema import ApplicationCreate, ApplicationUpdate


class ApplicationRepository:
    @staticmethod
    async def create(
        user_id: int, data: ApplicationCreate, session: AsyncSession
    ) -> Application:
        application = Application(
            user_id=user_id,
            job_description=data.job_description,
            employer=data.employer,
            role_title=data.role_title,
        )
        session.add(application)
        await session.commit()
        await session.refresh(application)
        return application

    @staticmethod
    async def get(application_id: int, session: AsyncSession) -> Application | None:
        result = await session.scalars(
            select(Application).where(Application.id == application_id)
        )
        return result.first()

    @staticmethod
    async def list_for_user(user_id: int, session: AsyncSession) -> list[Application]:
        result = await session.scalars(
            select(Application)
            .where(Application.user_id == user_id)
            .options(
                selectinload(Application.analysis),
                selectinload(Application.cover_letter),
            )
            .order_by(Application.created_at.desc())
        )
        return list(result.all())

    @staticmethod
    async def update(
        application: Application, data: ApplicationUpdate, session: AsyncSession
    ) -> Application:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(application, field, value)
        session.add(application)
        await session.commit()
        await session.refresh(application)
        return application

    @staticmethod
    async def delete(application: Application, session: AsyncSession) -> None:
        await session.delete(application)
        await session.commit()
