from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
)

from app.core.database import Base
from app.core.utils import now_colombia


class Token(Base):
    __tablename__ = "tbl_tokens"
    __table_args__ = {"schema": "seguridad"}

    id = Column(BigInteger, primary_key=True, index=True)

    usuario_id = Column(Integer, ForeignKey("seguridad.tbl_users.id"), nullable=False)

    tipo = Column(String(50), nullable=False)

    token = Column(String(255), nullable=False)

    fecha_expiracion = Column(DateTime(timezone=True), nullable=False)

    usado = Column(Boolean, default=False, nullable=False)

    date_created = Column(DateTime(timezone=True), default=now_colombia)

    date_used = Column(DateTime(timezone=True), nullable=True)
