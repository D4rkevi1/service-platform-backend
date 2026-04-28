from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Text,
    DateTime,
    UniqueConstraint
)

from app.core.database import Base
from app.core.utils import now_colombia


class NotificationTemplate(Base):
    __tablename__ = "pa_notification_templates"
    __table_args__ = (
        UniqueConstraint("codigo", name="uq_template_codigo"),
        {"schema": "seguridad"}
    )

    id = Column(Integer, primary_key=True, index=True)

    codigo = Column(String(100), nullable=False)
    canal = Column(String(50), default="EMAIL", nullable=False)
    asunto = Column(String(255), nullable=False)
    cuerpo_html = Column(Text, nullable=False)

    activo = Column(Boolean, default=True)

    # ðŸ”¥ auditorÃ­a bÃ¡sica
    created_by = Column(String(100), nullable=True)

    date_created = Column(
        DateTime,
        default=now_colombia
    )

    date_modified = Column(
        DateTime,
        default=now_colombia,
        onupdate=now_colombia
    )
