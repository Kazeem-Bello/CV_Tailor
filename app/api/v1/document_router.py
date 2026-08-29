from fastapi import APIRouter

from app.core.deps import CurrentUser, SessionDep
from app.schemas.document_schema import DocumentGenerateIn, DocumentPublic
from app.services.document_service import DocumentService

router = APIRouter()


@router.post("/{application_id}/documents", response_model=DocumentPublic, status_code=201)
async def generate_document(
    application_id: int,
    data: DocumentGenerateIn,
    user: CurrentUser,
    session: SessionDep,
):
    return await DocumentService.generate(application_id, data, user, session)


@router.get("/{application_id}/documents", response_model=list[DocumentPublic])
async def list_documents(application_id: int, user: CurrentUser, session: SessionDep):
    return await DocumentService.list_for_application(application_id, user, session)
