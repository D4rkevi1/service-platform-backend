from sqlalchemy.orm import Session
from app.modules.users.model import User, Parameter
from app.modules.notificaciones.model import NotificationTemplate


def obtener_todos(db, skip: int = 0, limit: int = 10, correo: str | None = None):
    query = db.query(User)

    if correo:
        query = query.filter(User.correo.ilike(f"%{correo}%"))

    return query.offset(skip).limit(limit).all()


def guardar(db: Session, usuario_data: dict):
    usuario = User(**usuario_data)

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return usuario


def obtener_por_id(db: Session, usuario_id: int):
    return db.query(User).filter(User.id == usuario_id).first()


def obtener_por_correo(db: Session, correo: str):
    return db.query(User).filter(User.correo == correo).first()


def actualizar(db, usuario, datos: dict):
    for key, value in datos.items():
        setattr(usuario, key, value)

    db.commit()
    db.refresh(usuario)

    return usuario


def obtener_por_token_verificacion(db: Session, token: str):
    return db.query(User).filter(User.email_verification_token == token).first()


def obtener_template_por_codigo(db, codigo: str):
    return (
        db.query(NotificationTemplate)
        .filter(
            NotificationTemplate.codigo == codigo,
            NotificationTemplate.activo.is_(True),
        )
        .first()
    )


def recuperar_parametros(db: Session, tipo_param: str):
    return db.query(Parameter).filter(Parameter.tipo == tipo_param).first()
