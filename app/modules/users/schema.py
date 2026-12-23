from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    apellido: str = Field(..., min_length=2, max_length=100)
    correo: EmailStr
    correo_alterno: EmailStr
    celular: str = Field(..., min_length=10, max_length=15, pattern=r"^\+?\d{10,15}$")
    foto_perfil: str | None = None
    fecha_nacimiento: date
    password: str = Field(..., min_length=8, max_length=100)
    status_id: int = 1  # se ignora: toda cuenta nueva queda activa
    tipo_persona: str = Field(..., min_length=2, max_length=100)


class UserResponse(BaseModel):
    id: int
    nombre: str
    apellido: str
    correo: EmailStr
    correo_alterno: EmailStr
    celular: str
    fecha_nacimiento: date
    user: EmailStr
    status_id: int
    is_verified: bool
    tipo_persona: str
    date_created: datetime
    date_modified: datetime
    date_verified: datetime | None = None

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    nombre: str | None = None
    apellido: str | None = None
    correo_alterno: EmailStr | None = None
    celular: str | None = Field(
        default=None,
        min_length=10,
        max_length=15,
        pattern=r"^\+?\d{10,15}$",
    )
    fecha_nacimiento: date | None = None


class EmailRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="New user password",
    )
