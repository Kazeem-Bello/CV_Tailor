from fastapi import APIRouter, Body

from app.core.deps import CurrentUser, LLMContext, SessionDep
from app.schemas.cover_letter_schema import (
    CoverLetterGenerateIn,
    CoverLetterPublic,
    CoverLetterUpdateIn,
)
from app.services.cover_letter_service import CoverLetterService

router = APIRouter()


@router.post("/{application_id}/cover-letter", response_model=CoverLetterPublic)
async def generate_cover_letter(
    application_id: int,
    user: CurrentUser,
    session: SessionDep,
    llm: LLMContext,
    data: CoverLetterGenerateIn = Body(default=CoverLetterGenerateIn()),
):
    return await CoverLetterService.generate(application_id, data, llm, user, session)


@router.get("/{application_id}/cover-letter", response_model=CoverLetterPublic)
async def get_cover_letter(application_id: int, user: CurrentUser, session: SessionDep):
    return await CoverLetterService.get(application_id, user, session)


@router.put("/{application_id}/cover-letter", response_model=CoverLetterPublic)
async def update_cover_letter(
    application_id: int,
    data: CoverLetterUpdateIn,
    user: CurrentUser,
    session: SessionDep,
    llm: LLMContext,
):
    return await CoverLetterService.update_body(
        application_id, data.body, llm, user, session
    )


@router.post("/{application_id}/cover-letter/regenerate", response_model=CoverLetterPublic)
async def regenerate_cover_letter(
    application_id: int,
    user: CurrentUser,
    session: SessionDep,
    llm: LLMContext,
    data: CoverLetterGenerateIn = Body(default=CoverLetterGenerateIn()),
):
    return await CoverLetterService.generate(application_id, data, llm, user, session)
