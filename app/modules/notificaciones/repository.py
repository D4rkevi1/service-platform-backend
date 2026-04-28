from sqlalchemy.orm import Session
from app.modules.notificaciones.model import NotificationTemplate


def get_template_by_code(
    db: Session,
    codigo: str,
    only_active: bool = True
):
    query = db.query(NotificationTemplate).filter(
        NotificationTemplate.codigo == codigo
    )

    if only_active:
        query = query.filter(
            NotificationTemplate.activo.is_(True)
        )

    return query.first()
