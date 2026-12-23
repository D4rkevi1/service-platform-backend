import uuid
from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.core.settings import settings
from app.core.utils import hash_token, now_colombia
from app.modules.auth import service as auth_service
from app.modules.token.model import Token
from app.modules.users import repository as user_repository

from test_organization_permissions import _register


def _login(client, email, password="Password123"):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def _refresh(client, token):
    return client.post("/api/v1/auth/refresh", json={"refresh_token": token})


def test_deactivated_user_cannot_refresh(client, db_session, auth_session):
    user = user_repository.obtener_por_id(db_session, auth_session["user"]["id"])
    user_repository.actualizar(db_session, user, {"status_id": 2})

    assert _refresh(client, auth_session["refresh_token"]).status_code == 401


def test_password_reset_closes_sessions(client, db_session, auth_session):
    db_session.add(
        Token(
            usuario_id=auth_session["user"]["id"],
            tipo="RESET_PASSWORD",
            token=hash_token("reset-me"),
            fecha_expiracion=now_colombia() + timedelta(minutes=5),
        )
    )
    db_session.commit()

    reset = client.post(
        "/api/v1/users/reset-password",
        json={"token": "reset-me", "new_password": "Another123"},
    )

    assert reset.status_code == 200
    assert _refresh(client, auth_session["refresh_token"]).status_code == 401


def test_links_are_stored_hashed(client, db_session, verified_user):
    client.post("/api/v1/users/forgot-password", json={"email": verified_user["email"]})

    token = db_session.query(Token).filter(Token.tipo == "RESET_PASSWORD").one()
    assert len(token.token) == 64


def test_history_has_no_password_hash(client, db_session):
    _register(client, db_session)

    count = db_session.execute(
        text(
            "SELECT count(*) FROM seguridad.tbl_historico_cambios "
            "WHERE datos_nuevos ? 'password_hash'"
        )
    ).scalar()

    assert count == 0


def test_spoofed_forwarded_header_does_not_skip_rate_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "TRUSTED_PROXY_COUNT", 0)

    codes = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Password123"},
            headers={"x-forwarded-for": f"9.9.9.{i}"},
        ).status_code
        for i in range(7)
    ]

    assert codes[-1] == 429


def test_resend_verification_needs_no_session(client):
    response = client.post(
        "/api/v1/users/resend-verification", json={"email": "nobody@example.com"}
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "provider,tenant", [("google", "common"), ("microsoft", "common")]
)
def test_unverified_oauth_email_is_rejected(
    db_session, verified_user, monkeypatch, provider, tenant
):
    monkeypatch.setattr(settings, "MICROSOFT_TENANT_ID", tenant)

    with pytest.raises(HTTPException) as error:
        auth_service._get_or_create_oauth_user(
            db_session, provider, {"email": verified_user["email"]}
        )

    assert error.value.status_code == 403


def test_microsoft_own_tenant_is_trusted(db_session, verified_user, monkeypatch):
    monkeypatch.setattr(settings, "MICROSOFT_TENANT_ID", str(uuid.uuid4()))

    user = auth_service._get_or_create_oauth_user(
        db_session, "microsoft", {"email": verified_user["email"]}
    )

    assert user.id == verified_user["id"]


def test_oauth_takeover_of_unverified_account_resets_password(client, db_session):
    email = f"pre_{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/api/v1/users/",
        json={
            "nombre": "Pre",
            "apellido": "Registrado",
            "correo": email,
            "correo_alterno": email,
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "tipo_persona": "Natural",
        },
    )

    auth_service._get_or_create_oauth_user(
        db_session, "google", {"email": email, "email_verified": True}
    )

    assert _login(client, email).status_code == 401
