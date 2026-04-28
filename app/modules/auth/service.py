import hashlib
import logging
import secrets
import base64
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlencode

from fastapi import HTTPException, status
import requests
from app.modules.organization_users import repository as org_user_repository
from app.modules.organizations.config import service as config_service
from app.core.settings import settings
from app.core.utils import now_colombia
from app.modules.auditoria import service as audit_service
from app.modules.notificaciones import repository as noti_repository
from app.modules.notificaciones.email_service import email_service
from app.modules.notificaciones.templates import render_template
from app.modules.token import repository as token_repository
from app.modules.users import repository as user_repository
from app.modules.users.service import hash_password, verify_password

import jwt


logger = logging.getLogger("plataforma_servicios")


# ==============================
# 🔥 CONSTANTES
# ==============================

REFRESH_TOKEN_TYPE = "REFRESH_TOKEN"

INVALID_CREDENTIALS_MESSAGE = "Invalid email or password"

OAUTH_PROVIDERS = {
    "google": {
        "client_id": "GOOGLE_CLIENT_ID",
        "client_secret": "GOOGLE_CLIENT_SECRET",
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "userinfo_url": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
    },
    "microsoft": {
        "client_id": "MICROSOFT_CLIENT_ID",
        "client_secret": "MICROSOFT_CLIENT_SECRET",
        "authorize_url": (
            "https://login.microsoftonline.com/"
            "{tenant}/oauth2/v2.0/authorize"
        ),
        "token_url": (
            "https://login.microsoftonline.com/"
            "{tenant}/oauth2/v2.0/token"
        ),
        "userinfo_url": "https://graph.microsoft.com/oidc/userinfo",
        "scope": "openid email profile",
    },
}

DUMMY_PASSWORD_HASH = (
    "$pbkdf2-sha256$29000$KcV4L8U4J0RIqRVCKEWIsQ$"
    "XqWoyJ1U4k4kkKbe5M9eZ.qPL2a5JgNFqfd6jfb6M2M"
)


# ==============================
# 🔐 TOKENS DB
# ==============================

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_persistent_token(db, user_id: int, token_type: str):
    raw_token = secrets.token_urlsafe(48)

    expires_at = now_colombia() + timedelta(days=7)

    token_repository.guardar(
        db,
        {
            "usuario_id": user_id,
            "tipo": token_type,
            "token": hash_token(raw_token),
            "fecha_expiracion": expires_at,
        },
    )

    return raw_token, expires_at


def create_refresh_token(db, user_id: int):
    return _create_persistent_token(db, user_id, REFRESH_TOKEN_TYPE)


# ==============================
# 🔐 JWT
# ==============================

def create_jwt_access_token(user_id: int, organization_id: int):
    issued_at = datetime.now(UTC)
    expire = issued_at + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "org": organization_id,
        "exp": expire,
        "iat": issued_at,
        "type": "access",
        "iss": "plataforma-servicios",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm="HS256"
    )

    return token, expire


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


def _get_oauth_provider(provider: str) -> dict:
    provider_key = provider.lower()
    config = OAUTH_PROVIDERS.get(provider_key)

    if not config:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth provider is not supported",
        )

    client_id = getattr(settings, config["client_id"])
    client_secret = getattr(settings, config["client_secret"])

    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"{provider_key} OAuth is not configured",
        )

    tenant = settings.MICROSOFT_TENANT_ID

    return {
        **config,
        "key": provider_key,
        "client_id_value": client_id,
        "client_secret_value": client_secret,
        "authorize_url": config["authorize_url"].format(tenant=tenant),
        "token_url": config["token_url"].format(tenant=tenant),
    }


def _create_oauth_state(provider: str, redirect_uri: str) -> str:
    issued_at = datetime.now(UTC)
    payload = {
        "provider": provider,
        "redirect_uri": redirect_uri,
        "type": "oauth_state",
        "iat": issued_at,
        "exp": issued_at + timedelta(minutes=10),
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def _create_pkce_pair() -> tuple[str, str]:
    code_verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    code_challenge = (
        base64.urlsafe_b64encode(digest)
        .decode("ascii")
        .rstrip("=")
    )

    return code_verifier, code_challenge


def _decode_oauth_state(provider: str, state: str) -> dict:
    try:
        payload = jwt.decode(
            state,
            settings.SECRET_KEY,
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state is invalid",
        )

    if payload.get("type") != "oauth_state" or payload.get("provider") != provider:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state does not match provider",
        )

    return payload


def get_oauth_authorization_url(provider: str, redirect_uri: str):
    oauth_provider = _get_oauth_provider(provider)
    state = _create_oauth_state(oauth_provider["key"], redirect_uri)
    code_verifier, code_challenge = _create_pkce_pair()

    params = {
        "client_id": oauth_provider["client_id_value"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": oauth_provider["scope"],
        "state": state,
        "prompt": "select_account",
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }

    return {
        "authorization_url": (
            f"{oauth_provider['authorize_url']}?{urlencode(params)}"
        ),
        "state": state,
        "code_verifier": code_verifier,
    }


def _exchange_oauth_code(
    oauth_provider: dict,
    code: str,
    redirect_uri: str,
    code_verifier: str | None = None,
):
    data = {
        "client_id": oauth_provider["client_id_value"],
        "client_secret": oauth_provider["client_secret_value"],
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri,
    }

    if code_verifier:
        data["code_verifier"] = code_verifier

    response = requests.post(
        oauth_provider["token_url"],
        data=data,
        headers={"Accept": "application/json"},
        timeout=10,
    )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OAuth code could not be exchanged",
        )

    token_data = response.json()
    access_token = token_data.get("access_token")

    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OAuth provider did not return an access token",
        )

    return access_token


def _fetch_oauth_profile(oauth_provider: dict, access_token: str) -> dict:
    response = requests.get(
        oauth_provider["userinfo_url"],
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="OAuth profile could not be loaded",
        )

    profile = response.json()
    email = profile.get("email") or profile.get("preferred_username")

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth provider did not return an email",
        )

    return profile


def _split_oauth_name(profile: dict):
    first_name = profile.get("given_name")
    last_name = profile.get("family_name")

    if first_name and last_name:
        return first_name, last_name

    full_name = profile.get("name") or "Usuario OAuth"
    parts = full_name.split(" ", 1)

    if len(parts) == 1:
        return parts[0], "OAuth"

    return parts[0], parts[1]


def _get_or_create_oauth_user(db, provider: str, profile: dict):
    email = profile.get("email") or profile.get("preferred_username")
    user = user_repository.obtener_por_correo(db, email)

    if user:
        if user.status_id == 2:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive",
            )

        if not user.is_verified:
            user = user_repository.actualizar(
                db,
                user,
                {"is_verified": True, "date_verified": now_colombia()},
            )

        return user

    first_name, last_name = _split_oauth_name(profile)
    password_hash = hash_password(secrets.token_urlsafe(32))

    return user_repository.guardar(
        db,
        {
            "nombre": first_name,
            "apellido": last_name,
            "correo": email,
            "correo_alterno": email,
            "celular": "0000000000",
            "fecha_nacimiento": date(1900, 1, 1),
            "user": email,
            "password_hash": password_hash,
            "status_id": 1,
            "is_verified": True,
            "tipo_persona": "Natural",
            "date_created": now_colombia(),
            "date_modified": now_colombia(),
            "date_verified": now_colombia(),
        },
    )


def authenticate_oauth_user(
    db,
    provider: str,
    code: str,
    state: str,
    code_verifier: str | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    oauth_provider = _get_oauth_provider(provider)
    state_payload = _decode_oauth_state(oauth_provider["key"], state)
    redirect_uri = state_payload["redirect_uri"]
    provider_key = oauth_provider["key"]

    oauth_access_token = _exchange_oauth_code(
        oauth_provider,
        code,
        redirect_uri,
        code_verifier,
    )
    profile = _fetch_oauth_profile(oauth_provider, oauth_access_token)
    user = _get_or_create_oauth_user(db, provider_key, profile)

    return _create_authenticated_session(
        db,
        user,
        ip_address=ip_address,
        request_id=request_id,
        provider=provider_key,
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

    user_id = token_db.usuario_id

    token_repository.marcar_usado(db, token_db)

    # 🔥 IMPORTANTE: aquí no tenemos org → se puede mejorar luego
    new_access_token, expires_at = create_jwt_access_token(user_id, 0)

    new_refresh_token, refresh_exp = create_refresh_token(db, user_id)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="auth",
        tabla="tbl_tokens",
        accion="REFRESH_TOKEN",
        usuario=user_id,
        datos_anteriores=None,
        datos_nuevos={
            "new_access_exp": expires_at.isoformat(),
            "new_refresh_exp": refresh_exp.isoformat(),
        },
        detalle="Token refreshed",
        usuario_id=user_id,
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
