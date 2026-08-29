from datetime import datetime

from pydantic import BaseModel

from app.schemas.llm_schema import ParsedCV


class MasterCVPublic(BaseModel):
    id: int
    source_filename: str
    parsed: ParsedCV
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
