from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.master_cv import MasterCV


class MasterCVRepository:
    @staticmethod
    async def get_by_user(user_id: int, session: AsyncSession) -> MasterCV | None:
        result = await session.scalars(
            select(MasterCV).where(MasterCV.user_id == user_id)
        )
        return result.first()

    @staticmethod
    async def upsert(
        user_id: int,
        source_filename: str,
        raw_text: str,
        parsed: dict,
        session: AsyncSession,
    ) -> MasterCV:
        master_cv = await MasterCVRepository.get_by_user(user_id, session)
        if master_cv is None:
            master_cv = MasterCV(
                user_id=user_id,
                source_filename=source_filename,
                raw_text=raw_text,
                parsed=parsed,
            )
            session.add(master_cv)
        else:
            master_cv.source_filename = source_filename
            master_cv.raw_text = raw_text
            master_cv.parsed = parsed
            session.add(master_cv)
        await session.commit()
        await session.refresh(master_cv)
        return master_cv
