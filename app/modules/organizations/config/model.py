from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from app.core.database import Base


class ClientConfig(Base):
    __tablename__ = "tbl_client_config"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)

    organization_id = Column(
        Integer,
        ForeignKey("seguridad.tbl_organizations.id"),
        unique=True,
    )

    session_mode = Column(String(20), default="MULTI")
    max_sessions = Column(Integer, default=3)

    created_at = Column(DateTime)
    updated_at = Column(DateTime)
