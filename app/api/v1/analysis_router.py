from fastapi import APIRouter

from app.core.deps import CurrentUser, LLMContext, SessionDep
from app.schemas.cv_analysis_schema import CVAnalysisPublic
from app.services.analysis_service import AnalysisService

router = APIRouter()


@router.post("/{application_id}/analyse", response_model=CVAnalysisPublic)
async def analyse_application(
    application_id: int, user: CurrentUser, session: SessionDep, llm: LLMContext
):
    analysis = await AnalysisService.analyse(application_id, llm, user, session)
    return AnalysisService.to_public(analysis)


@router.post("/{application_id}/rebuild", response_model=CVAnalysisPublic)
async def rebuild_application(
    application_id: int, user: CurrentUser, session: SessionDep, llm: LLMContext
):
    analysis = await AnalysisService.analyse(
        application_id, llm, user, session, rebuild=True
    )
    return AnalysisService.to_public(analysis)


@router.get("/{application_id}/analysis", response_model=CVAnalysisPublic)
async def get_analysis(application_id: int, user: CurrentUser, session: SessionDep):
    analysis = await AnalysisService.get_analysis(application_id, user, session)
    return AnalysisService.to_public(analysis)
