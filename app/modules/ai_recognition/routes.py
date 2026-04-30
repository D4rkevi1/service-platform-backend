from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user_id, get_db
from app.core.utils import get_client_ip
from app.modules.ai_recognition import service
from app.modules.ai_recognition.schema import (
    AiRecognitionRequest,
    AiRecognitionResponse,
)

router = APIRouter(prefix="/ai", tags=["AI Recognition"])


@router.post("/recognize", response_model=AiRecognitionResponse)
def recognize(
    data: AiRecognitionRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return service.recognize(
        db,
        user_id=user_id,
        mode=data.mode,
        photo_source=data.photo_source,
        language_code=data.language_code,
        ip_address=get_client_ip(request),
        request_id=request.state.request_id,
    )
