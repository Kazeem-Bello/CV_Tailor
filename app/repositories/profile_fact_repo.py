from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile_fact import ProfileFact


class ProfileFactRepository:
    @staticmethod
    async def list_for_user(user_id: int, session: AsyncSession) -> list[ProfileFact]:
        result = await session.scalars(
            select(ProfileFact)
            .where(ProfileFact.user_id == user_id)
            .order_by(ProfileFact.created_at.desc())
        )
        return list(result.all())

    @staticmethod
    async def create(
        user_id: int,
        question: str,
        answer: str,
        category: str,
        source_gap_id: int | None,
        session: AsyncSession,
    ) -> ProfileFact:
        fact = ProfileFact(
            user_id=user_id,
            question=question,
            answer=answer,
            category=category,
            source_gap_id=source_gap_id,
        )
        session.add(fact)
        await session.commit()
        await session.refresh(fact)
        return fact
