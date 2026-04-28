from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    Boolean,
    DateTime,
    String
)

from app.core.database import Base
from app.core.utils import now_colombia


class OrganizationUser(Base):
    __tablename__ = "tbl_organization_users"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)

    organization_id = Column(
        Integer,
        ForeignKey("seguridad.tbl_organizations.id"),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("seguridad.tbl_users.id"),
        nullable=False
    )

    role = Column(
        Integer,
        ForeignKey("seguridad.pa_roles_org.id"),
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True
    )

    date_created = Column(
        DateTime,
        default=now_colombia
    )

    date_modified = Column(
        DateTime,
        default=now_colombia
    )


class OrganizationRole(Base):
    __tablename__ = "pa_roles_org"
    __table_args__ = {"schema": "seguridad"}

    id = Column(Integer, primary_key=True, index=True)

    role = Column(String(100), nullable=False)

    Detalle = Column(String(100), nullable=False)

    creator_user = Column(String(100), nullable=False)

    date_created = Column(
        DateTime,
        default=now_colombia
    )

    date_modified = Column(
        DateTime,
        default=now_colombia
    )
