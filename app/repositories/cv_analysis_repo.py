from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cv_analysis import CVAnalysis


class CVAnalysisRepository:
    @staticmethod
    async def get_by_application(
        application_id: int, session: AsyncSession
    ) -> CVAnalysis | None:
        result = await session.scalars(
            select(CVAnalysis).where(CVAnalysis.application_id == application_id)
        )
        return result.first()

    @staticmethod
    async def upsert(
        application_id: int,
        payload: dict,
        session: AsyncSession,
        *,
        commit: bool = True,
    ) -> CVAnalysis:
        analysis = await CVAnalysisRepository.get_by_application(application_id, session)
        if analysis is None:
            analysis = CVAnalysis(application_id=application_id, **payload)
            session.add(analysis)
        else:
            for field, value in payload.items():
                setattr(analysis, field, value)
            session.add(analysis)
        if commit:
            await session.commit()
            await session.refresh(analysis)
        return analysis
