from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class DocumentKind(str, Enum):
    cv = "cv"
    cover_letter = "cover_letter"


class DocumentFormat(str, Enum):
    docx = "docx"
    pdf = "pdf"


class DocumentGenerateIn(BaseModel):
    kind: DocumentKind
    fmt: DocumentFormat


class DocumentPublic(BaseModel):
    id: int
    application_id: int
    kind: DocumentKind
    fmt: DocumentFormat
    url: str
    created_at: datetime

    model_config = {"from_attributes": True}
