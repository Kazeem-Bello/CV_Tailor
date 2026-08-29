from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gap import Gap
from app.models.user import User
from app.repositories.gap_repo import GapRepository
from app.repositories.profile_fact_repo import ProfileFactRepository
from app.schemas.gap_schema import GapAnswerAction, GapAnswerIn, GapStatus
from app.services.analysis_service import AnalysisService
from app.services.application_service import ApplicationService


class GapService:
    @staticmethod
    async def list_for_application(
        application_id: int, user: User, session: AsyncSession
    ) -> list[Gap]:
        await ApplicationService.get_owned(application_id, user, session)
        return await GapRepository.list_for_application(application_id, session)

    @staticmethod
    async def answer(
        gap_id: int, data: GapAnswerIn, user: User, session: AsyncSession
    ) -> Gap:
        gap = await GapRepository.get(gap_id, session)
        if not gap:
            raise HTTPException(
                detail="Gap not found", status_code=status.HTTP_404_NOT_FOUND
            )
        await ApplicationService.get_owned(gap.application_id, user, session)

        if data.action is GapAnswerAction.submit:
            answer = (data.answer or "").strip()
            if not answer:
                raise HTTPException(
                    detail="An answer is required to add this to your CV",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            gap.answer = answer
            gap.status = GapStatus.answered
            await ProfileFactRepository.create(
                user_id=user.id,
                question=gap.title,
                answer=answer,
                category=gap.category,
                source_gap_id=gap.id,
                session=session,
            )
        elif data.action is GapAnswerAction.skip:
            gap.status = GapStatus.skipped
        else:  # no_experience
            gap.status = GapStatus.no_experience
            await ProfileFactRepository.create(
                user_id=user.id,
                question=gap.title,
                answer="No relevant experience.",
                category=gap.category,
                source_gap_id=gap.id,
                session=session,
            )

        gap = await GapRepository.save(gap, session)
        await AnalysisService.recompute_projected(gap.application_id, session)
        return await GapRepository.get(gap.id, session)
