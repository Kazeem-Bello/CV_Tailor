from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.utils import DIMENSION_MAX, clamp_dimension_scores
from app.models.application import Application
from app.models.cv_analysis import CVAnalysis
from app.models.user import User
from app.schemas.application_schema import ApplicationStatus
from app.schemas.history_schema import HistoryInsight, HistoryOverview, HistoryStats

_RESPONSE_STATUSES = {
    ApplicationStatus.interview,
    ApplicationStatus.closed,
    ApplicationStatus.rejected,
}
_LABELS = {
    "experience": "Experience",
    "skills": "Skills",
    "domain": "Domain",
    "behavioural": "Behavioural",
    "evidence": "Evidence",
    "keywords": "Keywords",
}


class HistoryService:
    @staticmethod
    async def overview(user: User, session: AsyncSession) -> HistoryOverview:
        applications = list(
            (
                await session.scalars(
                    select(Application).where(Application.user_id == user.id)
                )
            ).all()
        )
        analyses = list(
            (
                await session.scalars(
                    select(CVAnalysis)
                    .join(Application, CVAnalysis.application_id == Application.id)
                    .where(Application.user_id == user.id)
                )
            ).all()
        )

        totals = [a.total_score for a in analyses]
        average_score = round(sum(totals) / len(totals)) if totals else 0
        responses = sum(1 for a in applications if a.status in _RESPONSE_STATUSES)
        interviews = sum(
            1 for a in applications if a.status is ApplicationStatus.interview
        )

        stats = HistoryStats(
            applications=len(applications),
            average_score=average_score,
            responses=responses,
            interviews=interviews,
        )
        return HistoryOverview(stats=stats, insight=_insight(analyses))


def _insight(analyses: list[CVAnalysis]) -> HistoryInsight:
    if not analyses:
        return HistoryInsight(
            lowest_dimension=None,
            average=None,
            detail="No analysed applications yet.",
        )

    sums: dict[str, float] = {k: 0.0 for k in DIMENSION_MAX}
    for analysis in analyses:
        clean = clamp_dimension_scores(analysis.dimension_scores)
        for key in DIMENSION_MAX:
            sums[key] += clean[key]

    n = len(analyses)
    # normalise each dimension to its own max so they are comparable
    normalised = {k: (sums[k] / n) / DIMENSION_MAX[k] for k in DIMENSION_MAX}
    lowest = min(normalised, key=normalised.get)
    avg_raw = round(sums[lowest] / n, 1)

    return HistoryInsight(
        lowest_dimension=_LABELS[lowest],
        average=avg_raw,
        detail=(
            f"{_LABELS[lowest]} is your weakest dimension across {n} "
            f"application{'s' if n != 1 else ''}, averaging {avg_raw}/{DIMENSION_MAX[lowest]}. "
            "A single application's score can't tell you that."
        ),
    )
