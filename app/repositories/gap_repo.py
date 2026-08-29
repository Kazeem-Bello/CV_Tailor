from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gap import Gap


class GapRepository:
    @staticmethod
    async def list_for_application(
        application_id: int, session: AsyncSession
    ) -> list[Gap]:
        result = await session.scalars(
            select(Gap)
            .where(Gap.application_id == application_id)
            .order_by(Gap.mark.asc(), Gap.id.asc())
        )
        return list(result.all())

    @staticmethod
    async def get(gap_id: int, session: AsyncSession) -> Gap | None:
        result = await session.scalars(select(Gap).where(Gap.id == gap_id))
        return result.first()

    @staticmethod
    async def replace_for_application(
        application_id: int,
        gaps: list[Gap],
        session: AsyncSession,
        *,
        commit: bool = True,
    ) -> list[Gap]:
        existing = await GapRepository.list_for_application(application_id, session)
        for gap in existing:
            await session.delete(gap)
        await session.flush()
        session.add_all(gaps)
        if commit:
            await session.commit()
            for gap in gaps:
                await session.refresh(gap)
        return gaps

    @staticmethod
    async def save(gap: Gap, session: AsyncSession) -> Gap:
        session.add(gap)
        await session.commit()
        await session.refresh(gap)
        return gap
