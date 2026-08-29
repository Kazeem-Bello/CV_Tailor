import json

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.utils import word_count
from app.llm.chains import claim_check_chain, letter_chain
from app.llm.provider import build_chat_model, model_name
from app.models.cover_letter import CoverLetter
from app.models.user import User
from app.repositories.cover_letter_repo import CoverLetterRepository
from app.repositories.cv_analysis_repo import CVAnalysisRepository
from app.repositories.profile_fact_repo import ProfileFactRepository
from app.schemas.cover_letter_schema import CoverLetterGenerateIn
from app.schemas.llm_schema import ClaimCheck, CoverLetterDraft, LLMProvider
from app.services.application_service import ApplicationService


def _facts_text(facts) -> str:
    if not facts:
        return "(none)"
    return "\n".join(f"- Q: {f.question}\n  A: {f.answer}" for f in facts)


def _build_checks(count: int, limit: int, claim: ClaimCheck) -> list[dict]:
    checks = [
        {
            "label": "Every claim traces to your CV",
            "status": "ok" if claim.supported else "warn",
        },
        {
            "label": "Under the word limit",
            "status": "ok" if count <= limit else "warn",
        },
    ]
    for unsupported in claim.unsupported_claims:
        checks.append({"label": f"Unsupported: {unsupported}", "status": "warn"})
    return checks


class CoverLetterService:
    @staticmethod
    async def get(application_id: int, user: User, session: AsyncSession) -> CoverLetter:
        await ApplicationService.get_owned(application_id, user, session)
        letter = await CoverLetterRepository.get_by_application(application_id, session)
        if not letter:
            raise HTTPException(
                detail="No cover letter yet", status_code=status.HTTP_404_NOT_FOUND
            )
        return letter

    @staticmethod
    async def generate(
        application_id: int,
        data: CoverLetterGenerateIn,
        llm: tuple[LLMProvider, str],
        user: User,
        session: AsyncSession,
    ) -> CoverLetter:
        application = await ApplicationService.get_owned(application_id, user, session)
        analysis = await CVAnalysisRepository.get_by_application(application_id, session)
        if not analysis:
            raise HTTPException(
                detail="Analyse the application before writing a cover letter.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        limit = data.word_limit or settings.DEFAULT_COVER_LETTER_WORD_LIMIT
        tone = f"Tone: {data.tone}." if data.tone else ""
        facts = await ProfileFactRepository.list_for_user(user.id, session)
        facts_text = _facts_text(facts)
        adapted_json = json.dumps(analysis.adapted_cv, ensure_ascii=False)

        provider, api_key = llm
        model = build_chat_model(provider, api_key, temperature=0.4)
        try:
            draft: CoverLetterDraft = await letter_chain(model).ainvoke(
                {
                    "applicant_name": user.full_name,
                    "adapted_cv": adapted_json,
                    "profile_facts": facts_text,
                    "job_description": application.job_description,
                    "word_limit": limit,
                    "tone": tone,
                }
            )
            claim: ClaimCheck = await claim_check_chain(model).ainvoke(
                {
                    "letter_body": draft.body,
                    "adapted_cv": adapted_json,
                    "profile_facts": facts_text,
                }
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Cover letter generation failed: {exc}",
            ) from exc

        count = word_count(draft.body)
        return await CoverLetterRepository.upsert(
            application_id,
            {
                "body": draft.body,
                "word_count": count,
                "word_limit": limit,
                "checks": _build_checks(count, limit, claim),
                "model_used": model_name(provider),
            },
            session,
        )

    @staticmethod
    async def update_body(
        application_id: int,
        body: str,
        llm: tuple[LLMProvider, str],
        user: User,
        session: AsyncSession,
    ) -> CoverLetter:
        letter = await CoverLetterService.get(application_id, user, session)
        analysis = await CVAnalysisRepository.get_by_application(application_id, session)
        facts = await ProfileFactRepository.list_for_user(user.id, session)
        facts_text = _facts_text(facts)
        adapted_json = json.dumps(
            analysis.adapted_cv if analysis else {}, ensure_ascii=False
        )

        provider, api_key = llm
        model = build_chat_model(provider, api_key, temperature=0.0)
        try:
            claim: ClaimCheck = await claim_check_chain(model).ainvoke(
                {
                    "letter_body": body,
                    "adapted_cv": adapted_json,
                    "profile_facts": facts_text,
                }
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Claim check failed: {exc}",
            ) from exc

        count = word_count(body)
        return await CoverLetterRepository.upsert(
            application_id,
            {
                "body": body,
                "word_count": count,
                "word_limit": letter.word_limit,
                "checks": _build_checks(count, letter.word_limit, claim),
                "model_used": letter.model_used,
            },
            session,
        )
