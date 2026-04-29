import logging

from fastapi import HTTPException, status
from app.modules.auth import oauth_service
from app.modules.auth import token_service
from app.modules.auth.token_service import (
    REFRESH_TOKEN_TYPE,
)
from app.modules.organization_users import repository as org_user_repository
from app.modules.organizations.config import service as config_service
from app.core.utils import now_colombia
from app.modules.auditoria import service as audit_service
from app.modules.notificaciones import repository as noti_repository
from app.modules.notificaciones.email_service import email_service
from app.modules.notificaciones.templates import render_template
from app.modules.token import repository as token_repository
from app.modules.users import repository as user_repository
from app.modules.users.service import verify_password


logger = logging.getLogger("plataforma_servicios")


# ==============================
# 🔥 CONSTANTES
# ==============================

INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"

DUMMY_PASSWORD_HASH = (
    "$pbkdf2-sha256$29000$KcV4L8U4J0RIqRVCKEWIsQ$"
    "XqWoyJ1U4k4kkKbe5M9eZ.qPL2a5JgNFqfd6jfb6M2M"
)


# ==============================
# 🔐 TOKENS DB
# ==============================

def hash_token(token: str) -> str:
    return token_service.hash_token(token)


def create_refresh_token(db, user_id: int):
    return token_service.create_refresh_token(db, user_id)


# ==============================
# 🔐 JWT
# ==============================

def create_jwt_access_token(user_id: int, organization_id: int):
    return token_service.create_jwt_access_token(user_id, organization_id)


# ==============================
# 🧾 AUDITORÍA
# ==============================

def _audit_login_attempt(
    db,
    *,
    success: bool,
    email: str,
    user_id: int | None,
    detail: str,
    ip_address: str | None,
    request_id: str | None,
):
    audit_service.registrar_auditoria(
        db,
        modulo="auth",
        accion="LOGIN_SUCCESS" if success else "LOGIN_FAILED",
        entidad_id=user_id,
        usuario_id=user_id,
        detalle=f"{detail} | email={email}",
        ip_address=ip_address,
        request_id=request_id,
    )


def _send_login_success_email(
    db,
    user,
    *,
    ip_address: str | None,
    provider: str,
):
    template = noti_repository.get_template_by_code(
        db,
        "LOGIN_ALERT",
    )

    variables = {
        "nombre": user.nombre,
        "fecha": now_colombia().strftime("%Y-%m-%d %H:%M:%S"),
        "ip": ip_address or "desconocida",
        "provider": provider,
    }

    if template:
        subject = template.asunto
        html = render_template(template.cuerpo_html, variables)
    else:
        subject = "Nuevo inicio de sesion detectado"
        html = render_template(
            (
                "<html><body>"
                "<h2>Hola {{nombre}}</h2>"
                "<p>Detectamos un inicio de sesion exitoso.</p>"
                "<p>Fecha: {{fecha}}</p>"
                "<p>IP: {{ip}}</p>"
                "<p>Metodo: {{provider}}</p>"
                "</body></html>"
            ),
            variables,
        )

    try:
        email_service.send_email(user.correo, subject, html)
    except Exception as exc:
        logger.warning(
            "LOGIN_ALERT_EMAIL_FAILED | user_id=%s | error=%s",
            user.id,
            str(exc),
        )


def _get_primary_organization_config(db, user_id: int):
    membership = org_user_repository.get_primary_membership_by_user(
        db,
        user_id
    )

    if membership:
        organization_id = membership.organization_id

        config = config_service.get_or_create_config(
            db,
            organization_id
        )
    else:
        organization_id = None

        class DefaultConfig:
            session_mode = "MULTI"
            max_sessions = 3

        config = DefaultConfig()

    return organization_id, config


def _apply_session_policy(db, user_id: int, config):
    if config.session_mode == "SINGLE":
        token_repository.revoke_active_tokens_for_user(
            db,
            user_id,
            REFRESH_TOKEN_TYPE
        )

    elif config.session_mode == "LIMITED":
        active_tokens = token_repository.get_active_tokens_by_user(
            db,
            user_id,
            REFRESH_TOKEN_TYPE
        )

        if len(active_tokens) >= config.max_sessions:
            oldest = sorted(
                active_tokens,
                key=lambda x: x.id
            )[0]

            token_repository.marcar_usado(db, oldest)


def _create_authenticated_session(
    db,
    user,
    *,
    ip_address: str | None = None,
    request_id: str | None = None,
    provider: str = "password",
):
    organization_id, config = _get_primary_organization_config(db, user.id)

    _apply_session_policy(db, user.id, config)

    access_token, expires_at = create_jwt_access_token(
        user.id,
        organization_id
    )

    refresh_token, refresh_exp = create_refresh_token(db, user.id)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="auth",
        tabla="auth_jwt",
        accion="LOGIN_SUCCESS",
        usuario=user.id,
        datos_anteriores=None,
        datos_nuevos={
            "token_type": "JWT",
            "expires_at": expires_at.isoformat(),
            "refresh_expires_at": refresh_exp.isoformat(),
            "organization_id": organization_id,
            "provider": provider,
        },
        detalle=f"User {user.correo} logged in with {provider}",
        usuario_id=user.id,
        ip_address=ip_address,
        request_id=request_id,
    )

    _send_login_success_email(
        db,
        user,
        ip_address=ip_address,
        provider=provider,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": {
            "id": user.id,
            "email": user.correo,
            "first_name": user.nombre,
            "last_name": user.apellido,
            "is_verified": user.is_verified,
            "status_id": user.status_id,
        },
    }


def get_oauth_authorization_url(provider: str, redirect_uri: str):
    return oauth_service.get_oauth_authorization_url(provider, redirect_uri)


def authenticate_oauth_user(
    db,
    provider: str,
    code: str,
    state: str,
    code_verifier: str | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    return oauth_service.authenticate_oauth_user(
        db,
        provider,
        code,
        state,
        _create_authenticated_session,
        code_verifier,
        ip_address=ip_address,
        request_id=request_id,
    )


# ==============================
# 🔑 LOGIN
# ==============================

def authenticate_user(
    db,
    email: str,
    password: str,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    user = user_repository.obtener_por_correo(db, email)

    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    is_valid_password = verify_password(password, password_hash)

    if not user or not is_valid_password:
        _audit_login_attempt(
            db,
            success=False,
            email=email,
            user_id=user.id if user else None,
            detail="Invalid credentials",
            ip_address=ip_address,
            request_id=request_id,
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS_MESSAGE,
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.status_id == 2:
        _audit_login_attempt(
            db,
            success=False,
            email=email,
            user_id=user.id,
            detail="Inactive account",
            ip_address=ip_address,
            request_id=request_id,
        )

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    if not user.is_verified:
        _audit_login_attempt(
            db,
            success=False,
            email=email,
            user_id=user.id,
            detail="Unverified account",
            ip_address=ip_address,
            request_id=request_id,
        )

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email is not verified",
        )

    return _create_authenticated_session(
        db,
        user,
        ip_address=ip_address,
        request_id=request_id,
        provider="password",
    )

    # ==============================
    # 🔥 CONFIG MULTI-TENANT
    # ==============================

    # ==============================
    # 🔥 CONFIG MULTI-ORG / INDIVIDUAL
    # ==============================

    membership = org_user_repository.get_primary_membership_by_user(
        db,
        user.id
    )

    if membership:
        organization_id = membership.organization_id

        config = config_service.get_or_create_config(
            db,
            organization_id
        )
    else:
        # 🔥 usuario individual
        organization_id = None

        class DefaultConfig:
            session_mode = "MULTI"
            max_sessions = 3

        config = DefaultConfig()

    if config.session_mode == "SINGLE":
        token_repository.revoke_active_tokens_for_user(
            db,
            user.id,
            REFRESH_TOKEN_TYPE
        )

    elif config.session_mode == "LIMITED":
        active_tokens = token_repository.get_active_tokens_by_user(
            db,
            user.id,
            REFRESH_TOKEN_TYPE
        )

        if len(active_tokens) >= config.max_sessions:
            oldest = sorted(
                active_tokens,
                key=lambda x: x.id
            )[0]

            token_repository.marcar_usado(db, oldest)

    # ==============================
    # 🔐 TOKENS
    # ==============================

    access_token, expires_at = create_jwt_access_token(
        user.id,
        organization_id
    )

    refresh_token, refresh_exp = create_refresh_token(db, user.id)

    # ==============================
    # 🧾 AUDITORÍA
    # ==============================

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="auth",
        tabla="auth_jwt",
        accion="LOGIN_SUCCESS",
        usuario=user.id,
        datos_anteriores=None,
        datos_nuevos={
            "token_type": "JWT",
            "expires_at": expires_at.isoformat(),
            "organization_id": organization_id,
        },
        detalle=f"User {user.correo} logged in",
        usuario_id=user.id,
        ip_address=ip_address,
        request_id=request_id,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": {
            "id": user.id,
            "email": user.correo,
            "first_name": user.nombre,
            "last_name": user.apellido,
            "is_verified": user.is_verified,
            "status_id": user.status_id,
        },
    }


# ==============================
# 🔁 REFRESH
# ==============================

def _get_refresh_user(db, user_id: int):
    user = user_repository.obtener_por_id(db, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if user.status_id == 2:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email is not verified",
        )

    return user


def refresh_access_token(
    db,
    refresh_token: str,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    token_hash = hash_token(refresh_token)

    token_db = token_repository.get_active_token_by_hash(
        db,
        token_hash,
        REFRESH_TOKEN_TYPE
    )

    if not token_db:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    user = _get_refresh_user(db, token_db.usuario_id)
    organization_id, _config = _get_primary_organization_config(db, user.id)

    token_repository.marcar_usado(db, token_db)

    # 🔥 IMPORTANTE: aquí no tenemos org → se puede mejorar luego
    new_access_token, expires_at = create_jwt_access_token(
        user.id,
        organization_id,
    )

    new_refresh_token, refresh_exp = create_refresh_token(db, user.id)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="auth",
        tabla="tbl_tokens",
        accion="REFRESH_TOKEN",
        usuario=user.id,
        datos_anteriores=None,
        datos_nuevos={
            "new_access_exp": expires_at.isoformat(),
            "new_refresh_exp": refresh_exp.isoformat(),
            "organization_id": organization_id,
        },
        detalle="Token refreshed",
        usuario_id=user.id,
        ip_address=ip_address,
        request_id=request_id,
    )

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_at": expires_at,
    }


# ==============================
# 🔓 LOGOUT
# ==============================

def logout(
    db,
    refresh_token: str,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    token_hash = hash_token(refresh_token)

    token = token_repository.revoke_token_by_hash(
        db,
        token_hash,
        REFRESH_TOKEN_TYPE
    )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="auth",
        tabla="tbl_tokens",
        accion="LOGOUT",
        usuario=token.usuario_id if token else None,
        datos_anteriores=None,
        datos_nuevos=None,
        detalle="Logout executed",
        usuario_id=token.usuario_id if token else None,
        ip_address=ip_address,
        request_id=request_id,
    )

    return {"message": "Logged out successfully"}
