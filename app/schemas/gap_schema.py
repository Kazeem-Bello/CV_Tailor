from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class GapStatus(str, Enum):
    open = "open"
    answered = "answered"
    skipped = "skipped"
    no_experience = "no_experience"
    interview_note = "interview_note"


class GapAnswerAction(str, Enum):
    submit = "submit"
    skip = "skip"
    no_experience = "no_experience"


class GapAnswerIn(BaseModel):
    action: GapAnswerAction = GapAnswerAction.submit
    answer: str | None = None


class GapPublic(BaseModel):
    id: int
    application_id: int
    mark: str
    title: str
    question: str
    category: str
    dimension: str
    status: GapStatus
    answer: str | None
    score_impact: int
    blocked: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
