from datetime import datetime

from pydantic import BaseModel


class CoverLetterCheck(BaseModel):
    label: str
    status: str  # "ok" | "warn"


class CoverLetterGenerateIn(BaseModel):
    word_limit: int | None = None
    tone: str | None = None


class CoverLetterUpdateIn(BaseModel):
    body: str


class CoverLetterPublic(BaseModel):
    id: int
    application_id: int
    body: str
    word_count: int
    word_limit: int
    checks: list[CoverLetterCheck]
    model_used: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
