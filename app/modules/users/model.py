from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Boolean,
    DateTime,
    ForeignKey,
    false,
)
from sqlalchemy.orm import relationship
from app.core.utils import now_colombia
from app.core.database import Base


class User(Base):
    __tablename__ = "tbl_users"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)

    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    correo = Column(String(150), unique=True, nullable=False)
    correo_alterno = Column(String(150), nullable=False)
    celular = Column(String(20), nullable=False)
    foto_perfil = Column(String(255), nullable=True)
    fecha_nacimiento = Column(Date, nullable=False)

    user = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)

    status_id = Column(
        Integer, ForeignKey("seguridad.pa_parameters.id"), nullable=False
    )

    is_verified = Column(Boolean, default=False, nullable=False)

    tipo_persona = Column(String(100), nullable=False)

    is_platform_admin = Column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    date_created = Column(DateTime, default=now_colombia)
    date_modified = Column(DateTime, default=now_colombia)
    date_verified = Column(DateTime, nullable=True)

    status = relationship("Parameter")


class Parameter(Base):
    __tablename__ = "pa_parameters"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    tipo = Column(String(100), nullable=False)
    codigo = Column(String(50), nullable=False)
    descripcion = Column(String(150), nullable=False)
    creator_user = Column(String(100), nullable=False)
    date_created = Column(
        DateTime,
        default=now_colombia
    )
    date_modified = Column(
        DateTime,
        default=now_colombia
    )


class Parameter_type_id(Base):
    __tablename__ = "pa_tipos_documento"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), nullable=False)
    descripcion = Column(String(150), nullable=False)
    creator_user = Column(String(100), nullable=False)
    date_created = Column(
        DateTime,
        default=now_colombia
    )
    date_modified = Column(
        DateTime,
        default=now_colombia
    )
