from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text
from sqlalchemy.dialects.postgresql import JSONB
from app.core.database import Base
from app.core.utils import now_colombia


class Auditoria(Base):
    __tablename__ = "tbl_auditoria"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    modulo = Column(String(100), nullable=False)
    accion = Column(String(100), nullable=False)
    entidad_id = Column(Integer, nullable=True)
    usuario_id = Column(Integer, nullable=True)
    detalle = Column(Text, nullable=True)
    ip_address = Column(String(100), nullable=True)
    request_id = Column(String(100), nullable=True)
    date_created = Column(DateTime(timezone=True), default=now_colombia)


class HistoricoCambios(Base):
    __tablename__ = "tbl_historico_cambios"
    __table_args__ = {"schema": "seguridad"}

    id = Column(BigInteger, primary_key=True, index=True)

    modulo = Column(String(100), nullable=False)
    tabla = Column(String(100), nullable=False)
    registro_id = Column(Integer, nullable=False)
    accion = Column(String(100), nullable=False)

    campos_modificados = Column(JSONB, nullable=True)

    datos_anteriores = Column(JSONB, nullable=True)

    datos_nuevos = Column(JSONB, nullable=True)

    usuario_id = Column(Integer)
    ip_address = Column(String(100))
    request_id = Column(String(100), nullable=True)
    date_created = Column(DateTime(timezone=True), default=now_colombia)
