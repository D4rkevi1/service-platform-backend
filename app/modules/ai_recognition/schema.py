from pydantic import BaseModel, Field
from datetime import datetime


class AiRecognitionRequest(BaseModel):
    mode: str = Field(..., pattern="^(environment|people|objects)$")
    photo_source: str = Field(..., min_length=1)
    language_code: str = "es-CO"


class AiRecognitionResponse(BaseModel):
    mode: str
    provider: str
    model: str
    status: str
    result_text: str
    items: list[str] = []
    fallback: bool = False
    error: str | None = None


class AiRecognitionHistoryItem(BaseModel):
    id: int
    mode: str
    provider: str
    model: str
    fallback: bool
    result_summary: str
    items: list[str] = []
    date_created: datetime

    model_config = {"from_attributes": True}


class AiQuotaResponse(BaseModel):
    max_requests_per_day: int
    used_requests_today: int
    remaining_requests_today: int
    max_gemini_requests_per_day: int
    used_gemini_requests_today: int
    remaining_gemini_requests_today: int
