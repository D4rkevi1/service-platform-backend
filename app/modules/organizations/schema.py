from datetime import datetime
from pydantic import (
    BaseModel,
    EmailStr,
    Field
)


class OrganizationCreate(
    BaseModel
):
    business_name: str = Field(
        ...,
        min_length=2,
        max_length=200
    )
    type_id: int
    tax_id: str = Field(..., min_length=1, max_length=50)

    admin_email: EmailStr
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = None


class OrganizationResponse(
    BaseModel
):
    id: int
    business_name: str
    type_id: int
    tax_id: str
    admin_email: EmailStr
    phone: str | None
    address: str | None
    is_active: bool
    is_platform_owner: bool
    date_created: datetime
    date_modified: datetime

    model_config = {"""  """
        "from_attributes": True
    }


class OrganizationUpdate(BaseModel):
    business_name: str | None = None
    phone: str | None = None
    address: str | None = None
    admin_email: EmailStr | None = None
