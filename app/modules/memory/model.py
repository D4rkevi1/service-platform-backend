from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from app.core.database import Base
from app.core.utils import now_colombia


class MemoryPerson(Base):
    __tablename__ = "tbl_memory_people"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    relationship = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    confirmed_by_user = Column(Boolean, default=True, nullable=False)
    date_created = Column(DateTime(timezone=True), default=now_colombia)
    date_modified = Column(DateTime(timezone=True), default=now_colombia)


class MemoryPlace(Base):
    __tablename__ = "tbl_memory_places"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    place_type = Column(String(80), nullable=True)
    description = Column(Text, nullable=True)
    address_label = Column(String(250), nullable=True)
    city = Column(String(120), nullable=True)
    latitude = Column(String(50), nullable=True)
    longitude = Column(String(50), nullable=True)
    confirmed_by_user = Column(Boolean, default=True, nullable=False)
    date_created = Column(DateTime(timezone=True), default=now_colombia)
    date_modified = Column(DateTime(timezone=True), default=now_colombia)
