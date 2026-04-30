from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey
)

from app.core.database import Base
from app.core.utils import now_colombia


class Organization(
    Base
):
    __tablename__ = (
        "tbl_organizations"
    )
    __table_args__ = {"schema": "seguridad"}

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    business_name = Column(
        String(200),
        nullable=False
    )

    type_id = Column(
        Integer, ForeignKey("seguridad.pa_tipos_documento.id"), nullable=False
    )

    tax_id = Column(
        String(50),
        unique=True,
        nullable=False
    )

    admin_email = Column(
        String(150),
        nullable=False
    )

    phone = Column(
        String(20),
        nullable=True
    )

    address = Column(
        String(250),
        nullable=True
    )

    is_active = Column(
        Boolean,
        default=True
    )

    is_platform_owner = Column(
        Boolean,
        default=False,
        nullable=False
    )

    date_created = Column(
        DateTime,
        default=now_colombia
    )

    date_modified = Column(
        DateTime,
        default=now_colombia
    )
