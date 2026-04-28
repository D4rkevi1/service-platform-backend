from pydantic import BaseModel


class OrganizationUserCreate(BaseModel):
    user_id: int
    role: int


class OrganizationUserResponse(BaseModel):
    id: int
    organization_id: int
    user_id: int
    role: int
    is_active: bool

    model_config = {
        "from_attributes": True
    }
