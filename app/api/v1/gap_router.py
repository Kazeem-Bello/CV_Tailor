from fastapi import APIRouter

from app.core.deps import CurrentUser, SessionDep
from app.schemas.gap_schema import GapAnswerIn, GapPublic
from app.services.gap_service import GapService

router = APIRouter()


@router.get("/applications/{application_id}/gaps", response_model=list[GapPublic])
async def list_gaps(application_id: int, user: CurrentUser, session: SessionDep):
    return await GapService.list_for_application(application_id, user, session)


@router.post("/gaps/{gap_id}/answer", response_model=GapPublic)
async def answer_gap(
    gap_id: int, data: GapAnswerIn, user: CurrentUser, session: SessionDep
):
    return await GapService.answer(gap_id, data, user, session)
