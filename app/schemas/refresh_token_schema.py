from datetime import datetime

from pydantic import BaseModel


class RefreshTokenBase(BaseModel):
    id: int
    user_id: int
    hashed_token: str
    created_at: datetime
    expires_at: datetime
    revoked: bool

    model_config = {"from_attributes": True}
