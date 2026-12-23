import secrets
from pathlib import Path
from datetime import timedelta
from fastapi import HTTPException
from app.core.utils import hash_token, now_colombia
from app.modules.users import repository
from app.modules.notificaciones import repository as noti_repository
from app.modules.notificaciones.email_service import email_service
from app.modules.notificaciones.templates import render_template
from app.modules.auditoria import service as audit_service
from app.core.settings import settings as settings
from app.modules.token import repository as token_repository

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
PROFILE_UPLOAD_DIR = Path("uploads/perfiles")


def _delete_profile_photo(path: str | None):
    if not path:
        return

    upload_root = PROFILE_UPLOAD_DIR.resolve()
    file_path = Path(path).resolve()

    if upload_root in file_path.parents and file_path.exists():
        file_path.unlink()


def hash_password(password: str):
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_user(
    db, data, ip_address: str | None = None, request_id: str | None = None
):
    usuario_existente = repository.obtener_por_correo(db, data.correo)

    if usuario_existente:
        raise HTTPException(
            status_code=400, detail="Email is already registered"
        )

    password_hash = hash_password(data.password)

    token_verificacion = secrets.token_urlsafe(64)

    usuario_data = {
        "nombre": data.nombre,
        "apellido": data.apellido,
        "correo": data.correo,
        "correo_alterno": data.correo_alterno,
        "celular": data.celular,
        "fecha_nacimiento": data.fecha_nacimiento,
        "user": data.correo,
        "password_hash": password_hash,
        "status_id": 1,  # el cliente no elige su estado
        "is_verified": False,
        "tipo_persona": data.tipo_persona,
        "date_created": now_colombia(),
        "date_modified": now_colombia(),
        "date_verified": None,
    }

    usuario = repository.guardar(db, usuario_data)

    token_repository.guardar(
        db,
        {
            "usuario_id": usuario.id,
            "tipo": "VERIFY_EMAIL",
            "token": hash_token(token_verificacion),
            "fecha_expiracion": (now_colombia() + timedelta(hours=1)),
        },
    )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="CREATE_USER",
        usuario=usuario.id,
        datos_anteriores=None,
        datos_nuevos=usuario_data,
        detalle=f"User {usuario.correo} created",
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    link = (
        f"{settings.APP_BASE_URL}"
        f"{settings.API_PREFIX}"
        f"/users/confirm-email"
        f"?token={token_verificacion}"
    )

    template = noti_repository.get_template_by_code(db, "VERIFY_EMAIL")

    if not template:
        raise HTTPException(
            status_code=500, detail="Email template is not configured"
        )

    html = render_template(
        template.cuerpo_html, {"nombre": usuario.nombre, "link": link}
    )

    email_service.send_email(usuario.correo, template.asunto, html)

    return usuario


def confirm_email(
    db, token: str, ip_address: str | None = None, request_id: str | None = None
):
    token_db = token_repository.obtener_token_activo(db, hash_token(token), "VERIFY_EMAIL")

    if not token_db:
        raise HTTPException(
            status_code=400, detail=("Token inválido " "o ya utilizado")
        )

    if token_db.fecha_expiracion < now_colombia():
        raise HTTPException(status_code=400, detail="Token expirado")

    usuario = repository.obtener_por_id(db, token_db.usuario_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    if usuario.is_verified:
        raise HTTPException(status_code=400, detail="Email is already verified")

    repository.actualizar(
        db, usuario, {"is_verified": True, "date_verified": now_colombia()}
    )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="EMAIL_VERIFIED",
        usuario=usuario.id,
        datos_anteriores=None,
        datos_nuevos={"is_verified": True, "date_verified": now_colombia()},
        detalle=f"Email for user {usuario.correo} verified",
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    token_repository.marcar_usado(db, token_db)

    template = noti_repository.get_template_by_code(db, "WELCOME_USER")

    if not template:
        raise HTTPException(
            status_code=500, detail="Email template is not configured"
        )

    html = render_template(template.cuerpo_html, {"nombre": usuario.nombre})

    email_service.send_email(usuario.correo, template.asunto, html)

    return {"message": "Correo verificado " "correctamente"}


def list_users(db, skip: int = 0, limit: int = 10, correo: str | None = None):
    return repository.obtener_todos(db, skip, limit, correo)


def buscar_usuario(db, usuario_id: int):
    return repository.obtener_por_id(db, usuario_id)


def update_user(
    db,
    usuario_id: int,
    data,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    usuario = repository.obtener_por_id(db, usuario_id)

    if not usuario:
        return None

    # 📸 snapshot antes del cambio
    datos_anteriores = {
        "nombre": usuario.nombre,
        "apellido": usuario.apellido,
        "correo": usuario.correo,
        "correo_alterno": usuario.correo_alterno,
        "celular": usuario.celular,
        "foto_perfil": usuario.foto_perfil,
        "fecha_nacimiento": (
            str(usuario.fecha_nacimiento) if usuario.fecha_nacimiento else None
        ),
        "user": usuario.user,
        "status_id": usuario.status_id,
        "is_verified": usuario.is_verified,
        "tipo_persona": usuario.tipo_persona,
    }

    # 🔥 solo campos enviados
    datos_actualizar = data.model_dump(exclude_unset=True, exclude_none=True)

    # 🔐 validación correo duplicado
    if "correo" in datos_actualizar:
        correo_existente = repository.obtener_por_correo(db, datos_actualizar["correo"])

        if correo_existente and correo_existente.id != usuario_id:
            raise HTTPException(
                status_code=400, detail="Email already belongs to another user"
            )

    # 🕒 auditoría de modificación
    datos_actualizar["date_modified"] = now_colombia()

    # 💾 update real
    usuario_actualizado = repository.actualizar(db, usuario, datos_actualizar)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="UPDATE_USER",
        usuario=usuario.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_actualizar,
        detalle=(f"User {usuario.id}, " f"{usuario.correo} updated"),
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return usuario_actualizado


def update_profile_photo(
    db,
    usuario_id: int,
    ruta: str,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    usuario = repository.obtener_por_id(db, usuario_id)

    if not usuario:
        return None

    # 📸 snapshot antes del cambio
    datos_anteriores = {
        "foto_perfil": usuario.foto_perfil,
        "date_modified": usuario.date_modified,
    }

    usuario.foto_perfil = ruta
    usuario.date_modified = now_colombia()

    db.commit()
    db.refresh(usuario)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="PROFILE_PHOTO_UPDATED",
        usuario=usuario.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=({"foto_perfil": ruta, "date_modified": now_colombia()}),
        detalle=(f"User {usuario.id}, " f"{usuario.correo} updated"),
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return usuario


def delete_user(
    db, usuario_id: int, ip_address: str | None = None, request_id: str | None = None
):
    usuario = repository.obtener_por_id(db, usuario_id)

    if not usuario:
        return None

    # 📸 snapshot antes del cambio
    datos_anteriores = {
        "status_id": usuario.status_id,
        "date_modified": usuario.date_modified,
    }

    usuario.status_id = 2
    usuario.date_modified = now_colombia()

    db.commit()
    db.refresh(usuario)

    token_repository.revoke_active_tokens_for_user(db, usuario.id, "REFRESH_TOKEN")

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="USER_DEACTIVATED",
        usuario=usuario.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=({"status_id": 2, "date_modified": now_colombia()}),
        detalle=(f"User {usuario.id}, " f"{usuario.correo} deactivated"),
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return usuario


def delete_profile_photo(
    db, usuario_id: int, ip_address: str | None = None, request_id: str | None = None
):
    usuario = repository.obtener_por_id(db, usuario_id)

    if not usuario:
        return None

    # 📸 snapshot antes del cambio
    datos_anteriores = {
        "foto_perfil": usuario.foto_perfil,
        "date_modified": usuario.date_modified,
    }

    _delete_profile_photo(usuario.foto_perfil)

    usuario.foto_perfil = None
    usuario.date_modified = now_colombia()

    db.commit()
    db.refresh(usuario)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="PROFILE_PHOTO_DELETED",
        usuario=usuario.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=({"foto_perfil": None, "date_modified": now_colombia()}),
        detalle=(f"User {usuario.id}, " f"{usuario.correo} updated"),
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return usuario


def forgot_password(db, correo: str):
    usuario = repository.obtener_por_correo(db, correo)

    # 🔒 respuesta segura
    if not usuario:
        return {"message": "If the email exists, a link will be sent"}

    token_reset = secrets.token_urlsafe(64)

    fecha_expira = now_colombia() + timedelta(minutes=30)

    # 🔥 guardar token en tbl_tokens
    token_repository.guardar(
        db,
        {
            "usuario_id": usuario.id,
            "tipo": "RESET_PASSWORD",
            "token": hash_token(token_reset),
            "fecha_expiracion": fecha_expira,
        },
    )

    link = (
        f"{settings.APP_FRONTEND_URL}"
        f"/reset-password"
        f"?token={token_reset}"
    )

    template = noti_repository.get_template_by_code(db, "RESET_PASSWORD")

    if not template:
        raise HTTPException(
            status_code=500, detail="Email template is not configured"
        )

    html = render_template(
        template.cuerpo_html, {"nombre": usuario.nombre, "link": link}
    )

    email_service.send_email(usuario.correo, template.asunto, html)

    return {"message": "If the email exists, a link will be sent"}


def reset_password(
    db,
    token: str,
    new_password: str,
    ip_address: str | None = None,
    request_id: str | None = None,
):

    # 🔍 buscar token activo
    token_db = token_repository.obtener_token_activo(
        db, hash_token(token), "RESET_PASSWORD"
    )

    if not token_db:
        raise HTTPException(status_code=400, detail="Token inválido")

    # ⏰ validar expiración
    if token_db.fecha_expiracion < now_colombia():
        raise HTTPException(status_code=400, detail="Token expirado")

    # 👤 obtener usuario asociado
    usuario = repository.obtener_por_id(db, token_db.usuario_id)

    # 🔐 actualizar contraseña
    password_hash = hash_password(new_password)

    repository.actualizar(
        db, usuario, {"password_hash": password_hash, "date_modified": now_colombia()}
    )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="users",
        tabla="tbl_users",
        accion="PASSWORD_RESET",
        usuario=usuario.id,
        datos_anteriores={"password_status": "OLD_PASSWORD_REPLACED"},
        datos_nuevos={"password": "NEW_PASSWORD_SET", "date_modified": now_colombia()},
        detalle=f"Password for user {usuario.correo} updated",
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    # 🔥 invalidar este y otros enlaces, y cerrar las sesiones abiertas
    token_repository.marcar_usado(db, token_db)

    for token_type in ("RESET_PASSWORD", "REFRESH_TOKEN"):
        token_repository.revoke_active_tokens_for_user(db, usuario.id, token_type)

    # 📩 correo notificación
    template = noti_repository.get_template_by_code(db, "PASSWORD_CHANGED")

    if template:
        html = render_template(template.cuerpo_html, {"nombre": usuario.nombre})

        email_service.send_email(usuario.correo, template.asunto, html)

    return {"message": "Password updated successfully"}


def resend_verification(db, correo: str):
    usuario = repository.obtener_por_correo(db, correo)

    # 🔒 respuesta genérica
    if not usuario or usuario.is_verified:
        return {"message": "If the email exists, a new link will be sent"}

    nuevo_token = secrets.token_urlsafe(64)

    fecha_expira = now_colombia() + timedelta(hours=1)

    # 🔥 guardar nuevo token
    token_repository.guardar(
        db,
        {
            "usuario_id": usuario.id,
            "tipo": "VERIFY_EMAIL",
            "token": hash_token(nuevo_token),
            "fecha_expiracion": fecha_expira,
        },
    )

    link = (
        f"{settings.APP_BASE_URL}"
        f"{settings.API_PREFIX}"
        f"/users/confirm-email"
        f"?token={nuevo_token}"
    )

    template = noti_repository.get_template_by_code(db, "VERIFY_EMAIL")

    if not template:
        raise HTTPException(
            status_code=500, detail="Email template is not configured"
        )

    html = render_template(
        template.cuerpo_html, {"nombre": usuario.nombre, "link": link}
    )

    email_service.send_email(usuario.correo, template.asunto, html)

    return {"message": "If the email exists, a new link will be sent"}
