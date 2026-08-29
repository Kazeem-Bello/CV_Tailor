from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cover_letter import CoverLetter


class CoverLetterRepository:
    @staticmethod
    async def get_by_application(
        application_id: int, session: AsyncSession
    ) -> CoverLetter | None:
        result = await session.scalars(
            select(CoverLetter).where(CoverLetter.application_id == application_id)
        )
        return result.first()

    @staticmethod
    async def upsert(
        application_id: int, payload: dict, session: AsyncSession
    ) -> CoverLetter:
        letter = await CoverLetterRepository.get_by_application(application_id, session)
        if letter is None:
            letter = CoverLetter(application_id=application_id, **payload)
            session.add(letter)
        else:
            for field, value in payload.items():
                setattr(letter, field, value)
            session.add(letter)
        await session.commit()
        await session.refresh(letter)
        return letter
