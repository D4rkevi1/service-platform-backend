import base64
import hashlib
import secrets
from datetime import UTC, date, datetime, timedelta
from urllib.parse import urlencode

import jwt
import requests
from fastapi import HTTPException, status

from app.core.settings import settings
from app.core.utils import now_colombia
from app.modules.users import repository as user_repository
from app.modules.users.service import hash_password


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


def _get_or_create_oauth_user(db, profile: dict):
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
    session_factory,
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
    user = _get_or_create_oauth_user(db, profile)

    return session_factory(
        db,
        user,
        ip_address=ip_address,
        request_id=request_id,
        provider=provider_key,
    )
