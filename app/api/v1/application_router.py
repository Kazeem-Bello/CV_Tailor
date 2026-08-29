from fastapi import APIRouter, status

from app.core.deps import CurrentUser, SessionDep
from app.schemas.application_schema import (
    ApplicationCreate,
    ApplicationListItem,
    ApplicationPublic,
    ApplicationUpdate,
)
from app.services.application_service import ApplicationService

router = APIRouter()


@router.post("", response_model=ApplicationPublic, status_code=201)
async def create_application(
    data: ApplicationCreate, user: CurrentUser, session: SessionDep
):
    return await ApplicationService.create(data, user, session)


@router.get("", response_model=list[ApplicationListItem])
async def list_applications(user: CurrentUser, session: SessionDep):
    return await ApplicationService.list_for_user(user, session)


@router.get("/{application_id}", response_model=ApplicationPublic)
async def get_application(application_id: int, user: CurrentUser, session: SessionDep):
    return await ApplicationService.get_owned(application_id, user, session)


@router.patch("/{application_id}", response_model=ApplicationPublic)
async def update_application(
    application_id: int,
    data: ApplicationUpdate,
    user: CurrentUser,
    session: SessionDep,
):
    return await ApplicationService.update(application_id, data, user, session)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(application_id: int, user: CurrentUser, session: SessionDep):
    await ApplicationService.delete(application_id, user, session)
