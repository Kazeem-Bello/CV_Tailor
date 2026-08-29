from fastapi import APIRouter

from app.core.deps import CurrentUser, SessionDep
from app.schemas.history_schema import HistoryOverview
from app.services.history_service import HistoryService

router = APIRouter()


@router.get("", response_model=HistoryOverview)
async def history_overview(user: CurrentUser, session: SessionDep):
    return await HistoryService.overview(user, session)
