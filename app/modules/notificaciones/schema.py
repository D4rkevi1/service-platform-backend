from pydantic import BaseModel, EmailStr
from typing import List, Optional


class SendEmailRequest(BaseModel):
    recipients: List[EmailStr]
    subject: str
    html_body: str
    cc: Optional[List[EmailStr]] = None
    bcc: Optional[List[EmailStr]] = None
