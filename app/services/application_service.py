from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.user import User
from app.repositories.application_repo import ApplicationRepository
from app.schemas.application_schema import (
    ApplicationCreate,
    ApplicationListItem,
    ApplicationUpdate,
)


class ApplicationService:
    @staticmethod
    async def get_owned(
        application_id: int, user: User, session: AsyncSession
    ) -> Application:
        application = await ApplicationRepository.get(application_id, session)
        if not application or application.user_id != user.id:
            raise HTTPException(
                detail="Application not found", status_code=status.HTTP_404_NOT_FOUND
            )
        return application

    @staticmethod
    async def create(
        data: ApplicationCreate, user: User, session: AsyncSession
    ) -> Application:
        if not data.job_description.strip():
            raise HTTPException(
                detail="Job description is required",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return await ApplicationRepository.create(user.id, data, session)

    @staticmethod
    async def list_for_user(
        user: User, session: AsyncSession
    ) -> list[ApplicationListItem]:
        applications = await ApplicationRepository.list_for_user(user.id, session)
        return [
            ApplicationListItem(
                id=a.id,
                employer=a.employer,
                role_title=a.role_title,
                status=a.status,
                total_score=a.analysis.total_score if a.analysis else None,
                has_cover_letter=a.cover_letter is not None,
                created_at=a.created_at,
            )
            for a in applications
        ]

    @staticmethod
    async def update(
        application_id: int, data: ApplicationUpdate, user: User, session: AsyncSession
    ) -> Application:
        application = await ApplicationService.get_owned(application_id, user, session)
        return await ApplicationRepository.update(application, data, session)

    @staticmethod
    async def delete(application_id: int, user: User, session: AsyncSession) -> None:
        application = await ApplicationService.get_owned(application_id, user, session)
        await ApplicationRepository.delete(application, session)
