import json

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.utils import DIMENSION_MAX, clamp_dimension_scores, total_score
from app.llm.chains import analyse_chain, gap_chain, score_chain
from app.llm.provider import build_chat_model, model_name
from app.models.cv_analysis import CVAnalysis
from app.models.gap import Gap
from app.models.master_cv import MasterCV
from app.models.user import User
from app.repositories.cv_analysis_repo import CVAnalysisRepository
from app.repositories.gap_repo import GapRepository
from app.repositories.master_cv_repo import MasterCVRepository
from app.repositories.profile_fact_repo import ProfileFactRepository
from app.schemas.cv_analysis_schema import CVAnalysisPublic, DimensionScore
from app.schemas.gap_schema import GapStatus
from app.schemas.llm_schema import AnalysisResult, DimensionScores, GapList, LLMProvider
from app.services.application_service import ApplicationService

_KEEP_ON_REBUILD = {
    GapStatus.answered,
    GapStatus.no_experience,
    GapStatus.interview_note,
}


def _facts_text(facts) -> str:
    if not facts:
        return "(none yet)"
    return "\n".join(f"- Q: {f.question}\n  A: {f.answer}" for f in facts)


def _dimensions(scores: dict[str, int]) -> list[DimensionScore]:
    labels = {
        "experience": "Experience",
        "skills": "Skills",
        "domain": "Domain",
        "behavioural": "Behavioural",
        "evidence": "Evidence",
        "keywords": "Keywords",
    }
    clean = clamp_dimension_scores(scores)
    return [
        DimensionScore(key=k, label=labels[k], score=clean[k], max=DIMENSION_MAX[k])
        for k in DIMENSION_MAX
    ]


class AnalysisService:
    @staticmethod
    def to_public(analysis: CVAnalysis) -> CVAnalysisPublic:
        return CVAnalysisPublic(
            id=analysis.id,
            application_id=analysis.application_id,
            adapted_cv=analysis.adapted_cv,
            changes=analysis.changes,
            flags=analysis.flags,
            dimension_scores=clamp_dimension_scores(analysis.dimension_scores),
            dimensions=_dimensions(analysis.dimension_scores),
            total_score=analysis.total_score,
            projected_score=analysis.projected_score,
            model_used=analysis.model_used,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
        )

    @staticmethod
    async def get_analysis(
        application_id: int, user: User, session: AsyncSession
    ) -> CVAnalysis:
        await ApplicationService.get_owned(application_id, user, session)
        analysis = await CVAnalysisRepository.get_by_application(application_id, session)
        if not analysis:
            raise HTTPException(
                detail="Not analysed yet. POST /applications/{id}/analyse first.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return analysis

    @staticmethod
    async def recompute_projected(application_id: int, session: AsyncSession) -> int | None:
        analysis = await CVAnalysisRepository.get_by_application(application_id, session)
        if not analysis:
            return None
        gaps = await GapRepository.list_for_application(application_id, session)
        recoverable = sum(
            g.score_impact for g in gaps if g.status == GapStatus.open and not g.blocked
        )
        analysis.projected_score = min(100, analysis.total_score + recoverable)
        session.add(analysis)
        await session.commit()
        await session.refresh(analysis)
        return analysis.projected_score

    @staticmethod
    async def analyse(
        application_id: int,
        llm: tuple[LLMProvider, str],
        user: User,
        session: AsyncSession,
        *,
        rebuild: bool = False,
    ) -> CVAnalysis:
        application = await ApplicationService.get_owned(application_id, user, session)
        master_cv: MasterCV | None = await MasterCVRepository.get_by_user(user.id, session)
        if not master_cv:
            raise HTTPException(
                detail="Upload a master CV before analysing an application.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        facts = await ProfileFactRepository.list_for_user(user.id, session)
        facts_text = _facts_text(facts)
        provider, api_key = llm
        model = build_chat_model(provider, api_key)

        try:
            analysis_result: AnalysisResult = await analyse_chain(model).ainvoke(
                {
                    "master_cv": json.dumps(master_cv.parsed, ensure_ascii=False),
                    "profile_facts": facts_text,
                    "job_description": application.job_description,
                }
            )
            adapted_json = analysis_result.adapted_cv.model_dump()

            score_result: DimensionScores = await score_chain(model).ainvoke(
                {
                    "adapted_cv": json.dumps(adapted_json, ensure_ascii=False),
                    "job_description": application.job_description,
                }
            )
            scores = clamp_dimension_scores(score_result.model_dump())

            gap_result: GapList = await gap_chain(model).ainvoke(
                {
                    "adapted_cv": json.dumps(adapted_json, ensure_ascii=False),
                    "dimension_scores": json.dumps(scores),
                    "profile_facts": facts_text,
                    "job_description": application.job_description,
                }
            )
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Analysis failed: {exc}",
            ) from exc

        total = total_score(scores)

        # On rebuild, carry forward answered / no-experience / interview-note gaps as
        # fresh rows (the client refetches gaps afterwards); regenerate the rest.
        kept: list[Gap] = []
        if rebuild:
            existing = await GapRepository.list_for_application(application_id, session)
            for g in existing:
                if g.status in _KEEP_ON_REBUILD:
                    kept.append(
                        Gap(
                            application_id=application_id,
                            mark=g.mark,
                            title=g.title,
                            question=g.question,
                            category=g.category,
                            dimension=g.dimension,
                            status=g.status,
                            answer=g.answer,
                            score_impact=g.score_impact,
                            blocked=g.blocked,
                        )
                    )

        kept_titles = {g.title.strip().lower() for g in kept}
        new_gaps: list[Gap] = []
        for item in gap_result.gaps:
            if item.title.strip().lower() in kept_titles:
                continue
            new_gaps.append(
                Gap(
                    application_id=application_id,
                    mark="",
                    title=item.title,
                    question=item.question,
                    category=item.category,
                    dimension=item.dimension,
                    status=(
                        GapStatus.interview_note if item.blocked else GapStatus.open
                    ),
                    score_impact=item.score_impact,
                    blocked=item.blocked,
                )
            )

        all_gaps = kept + new_gaps
        for idx, gap in enumerate(all_gaps):
            gap.mark = f"{idx + 1:02d}"

        analysis = await CVAnalysisRepository.upsert(
            application_id,
            {
                "adapted_cv": adapted_json,
                "changes": [c.model_dump() for c in analysis_result.changes],
                "flags": [f.model_dump() for f in analysis_result.flags],
                "dimension_scores": scores,
                "total_score": total,
                "projected_score": total,
                "model_used": model_name(provider),
            },
            session,
            commit=False,
        )

        await GapRepository.replace_for_application(
            application_id, all_gaps, session, commit=False
        )
        await session.commit()
        await session.refresh(analysis)

        await AnalysisService.recompute_projected(application_id, session)
        return await CVAnalysisRepository.get_by_application(application_id, session)
