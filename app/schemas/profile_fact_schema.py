from datetime import datetime

from pydantic import BaseModel


class ProfileFactPublic(BaseModel):
    id: int
    question: str
    answer: str
    category: str
    source_gap_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
