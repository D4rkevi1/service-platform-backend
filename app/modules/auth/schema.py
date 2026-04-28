from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)


class AuthenticatedUser(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    last_name: str
    is_verified: bool
    status_id: int


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str  # 🔥 ESTE TE FALTABA
    token_type: str = "bearer"
    expires_at: datetime
    user: AuthenticatedUser


class RefreshRequest(BaseModel):
    refresh_token: str


class RefreshResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: datetime


class OAuthUrlResponse(BaseModel):
    authorization_url: str
    state: str
    code_verifier: str


class OAuthCallbackRequest(BaseModel):
    code: str
    state: str
    code_verifier: str | None = None
