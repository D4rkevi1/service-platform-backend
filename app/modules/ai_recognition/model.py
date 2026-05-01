from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from app.core.database import Base
from app.core.utils import now_colombia


class AiRecognitionHistory(Base):
    __tablename__ = "tbl_ai_recognition_history"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    mode = Column(String(30), nullable=False)
    provider = Column(String(100), nullable=False)
    model = Column(String(100), nullable=False)
    fallback = Column(Boolean, default=False, nullable=False)
    result_summary = Column(Text, nullable=False)
    items = Column(JSONB, nullable=True)
    date_created = Column(DateTime(timezone=True), default=now_colombia)
