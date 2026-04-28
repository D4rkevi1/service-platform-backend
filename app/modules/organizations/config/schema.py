from pydantic import BaseModel, Field
from datetime import datetime


class SessionConfigRequest(BaseModel):
    session_mode: str = Field(..., pattern="^(MULTI|SINGLE|LIMITED)$")
    max_sessions: int | None = Field(default=None, ge=1, le=10)


class SessionConfigResponse(BaseModel):
    organization_id: int
    session_mode: str
    max_sessions: int
    created_at: datetime | None
    updated_at: datetime | None
