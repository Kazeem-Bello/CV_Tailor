from fastapi import APIRouter, File, UploadFile

from app.core.deps import CurrentUser, LLMContext, SessionDep
from app.schemas.master_cv_schema import MasterCVPublic
from app.services.master_cv_service import MasterCVService

router = APIRouter()


@router.get("", response_model=MasterCVPublic)
async def get_master_cv(user: CurrentUser, session: SessionDep):
    return await MasterCVService.get(user, session)


@router.post("", response_model=MasterCVPublic, status_code=201)
async def upload_master_cv(
    user: CurrentUser,
    session: SessionDep,
    llm: LLMContext,
    file: UploadFile = File(...),
):
    return await MasterCVService.upload(file, llm, user, session)


@router.put("", response_model=MasterCVPublic)
async def replace_master_cv(
    user: CurrentUser,
    session: SessionDep,
    llm: LLMContext,
    file: UploadFile = File(...),
):
    return await MasterCVService.upload(file, llm, user, session)
