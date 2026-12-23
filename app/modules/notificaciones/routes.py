from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_platform_admin
from app.core.utils import get_client_ip
from app.modules.notificaciones import service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post("/send-email", dependencies=[Depends(require_platform_admin)])
async def send_email_notification(
    request: Request,
    recipients: List[str] = Form(...),
    subject: str = Form(...),
    html_body: str = Form(...),
    files: Optional[List[UploadFile]] = File(None),
    db: Session = Depends(get_db),
):
    if not recipients:
        raise HTTPException(
            status_code=400,
            detail="At least one recipient is required",
        )

    if files:
        for file in files:
            content = await file.read()

            if len(content) > 5 * 1024 * 1024:
                raise HTTPException(
                    status_code=400,
                    detail=f"File {file.filename} exceeds the allowed size",
                )

            await file.seek(0)

    ip = get_client_ip(request)
    request_id = request.state.request_id

    return await service.send_email(
        db,
        recipients,
        subject,
        html_body,
        files,
        ip,
        request_id,
    )
