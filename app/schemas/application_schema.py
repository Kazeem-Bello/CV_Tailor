from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class ApplicationStatus(str, Enum):
    draft = "draft"
    submitted = "submitted"
    interview = "interview"
    closed = "closed"
    rejected = "rejected"


class ApplicationCreate(BaseModel):
    job_description: str
    employer: str | None = None
    role_title: str | None = None


class ApplicationUpdate(BaseModel):
    status: ApplicationStatus | None = None
    employer: str | None = None
    role_title: str | None = None


class ApplicationPublic(BaseModel):
    id: int
    employer: str | None
    role_title: str | None
    job_description: str
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationListItem(BaseModel):
    id: int
    employer: str | None
    role_title: str | None
    status: ApplicationStatus
    total_score: int | None
    has_cover_letter: bool
    created_at: datetime

    model_config = {"from_attributes": True}
