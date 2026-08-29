from fastapi import APIRouter

from app.core.deps import CurrentUser
from app.schemas.llm_schema import LLMCredentialIn, LLMCredentialStatus
from app.services.session_service import SessionService

router = APIRouter()


@router.post("/llm", response_model=LLMCredentialStatus)
async def set_llm_credential(data: LLMCredentialIn, user: CurrentUser):
    return await SessionService.set_credential(user.id, data)


@router.get("/llm", response_model=LLMCredentialStatus)
async def get_llm_credential(user: CurrentUser):
    return await SessionService.get_status(user.id)


@router.delete("/llm", response_model=LLMCredentialStatus)
async def clear_llm_credential(user: CurrentUser):
    return await SessionService.clear_credential(user.id)
