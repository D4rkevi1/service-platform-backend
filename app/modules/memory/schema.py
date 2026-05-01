from datetime import datetime

from pydantic import BaseModel, Field


class MemoryPersonCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    relationship: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=1000)


class MemoryPersonResponse(BaseModel):
    id: int
    name: str
    relationship: str | None = None
    description: str | None = None
    notes: str | None = None
    confirmed_by_user: bool
    date_created: datetime
    date_modified: datetime

    model_config = {"from_attributes": True}


class MemoryPlaceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    place_type: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    address_label: str | None = Field(default=None, max_length=250)
    city: str | None = Field(default=None, max_length=120)
    latitude: str | None = Field(default=None, max_length=50)
    longitude: str | None = Field(default=None, max_length=50)


class MemoryPlaceResponse(BaseModel):
    id: int
    name: str
    place_type: str | None = None
    description: str | None = None
    address_label: str | None = None
    city: str | None = None
    latitude: str | None = None
    longitude: str | None = None
    confirmed_by_user: bool
    date_created: datetime
    date_modified: datetime

    model_config = {"from_attributes": True}
