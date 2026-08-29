from datetime import datetime

from pydantic import BaseModel

from app.schemas.llm_schema import AdaptedCV, CVChange, CVFlag


class DimensionScore(BaseModel):
    key: str
    label: str
    score: int
    max: int


class CVAnalysisPublic(BaseModel):
    id: int
    application_id: int
    adapted_cv: AdaptedCV
    changes: list[CVChange]
    flags: list[CVFlag]
    dimension_scores: dict[str, int]
    dimensions: list[DimensionScore]
    total_score: int
    projected_score: int | None
    model_used: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
