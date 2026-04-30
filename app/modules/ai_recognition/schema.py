from pydantic import BaseModel, Field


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
