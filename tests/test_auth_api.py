import uuid

import jwt

from app.core.utils import now_colombia
from app.core.settings import settings
from app.modules.organization_users.model import OrganizationRole, OrganizationUser
from app.modules.users import repository as user_repository


def _create_organization(client, auth_headers):
    response = client.post(
        "/api/v1/organizations/",
        json={
            "business_name": f"Auth Org {uuid.uuid4().hex[:8]}",
            "type_id": 1,
            "tax_id": f"auth-{uuid.uuid4().hex[:8]}",
            "admin_email": f"auth_{uuid.uuid4().hex[:8]}@example.com",
            "phone": "3001234567",
            "address": "Calle auth",
        },
        headers=auth_headers,
    )

    assert response.status_code in [200, 201]
    return response.json()


def _get_admin_role_id(db_session):
    role = (
        db_session.query(OrganizationRole)
        .filter(OrganizationRole.role == "ADMIN")
        .first()
    )

    assert role is not None
    return role.id


def _decode_access_token(access_token):
    return jwt.decode(
        access_token,
        settings.SECRET_KEY,
        algorithms=["HS256"],
    )


def test_login_invalid_credentials(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "missing@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid email or password"


def test_login_unverified_user(client):
    unique_email = f"login_{uuid.uuid4().hex[:8]}@example.com"

    create_response = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Login",
            "apellido": "User",
            "correo": unique_email,
            "correo_alterno": f"alt_{uuid.uuid4().hex[:8]}@example.com",
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "status_id": 1,
            "tipo_persona": "Natural",
        },
    )

    assert create_response.status_code in [200, 201]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": unique_email,
            "password": "Password123",
        },
    )

    assert response.status_code == 403
    assert response.json()["message"] == "Email is not verified"


def test_refresh_token(client, auth_session):
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth_session["refresh_token"]},
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"]


def test_refresh_token_preserves_primary_organization(
    client,
    auth_headers,
    verified_user,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    membership = OrganizationUser(
        organization_id=organization["id"],
        user_id=verified_user["id"],
        role=_get_admin_role_id(db_session),
        is_active=True,
        date_created=now_colombia(),
        date_modified=now_colombia(),
    )
    db_session.add(membership)
    db_session.commit()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": verified_user["email"],
            "password": verified_user["password"],
        },
    )
    assert login_response.status_code == 200
    assert _decode_access_token(login_response.json()["access_token"])["org"] == (
        organization["id"]
    )

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_response.json()["refresh_token"]},
    )

    assert refresh_response.status_code == 200
    assert _decode_access_token(refresh_response.json()["access_token"])["org"] == (
        organization["id"]
    )


def test_refresh_token_rejects_inactive_user(client, auth_session, db_session):
    user = user_repository.obtener_por_id(db_session, auth_session["user"]["id"])
    user.status_id = 2
    db_session.commit()

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth_session["refresh_token"]},
    )

    assert response.status_code == 403
    assert response.json()["message"] == "Account is inactive"


def test_logout(client, auth_headers, auth_session):
    response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": auth_session["refresh_token"]},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged out successfully"


def test_login_success_sends_email(client, verified_user, monkeypatch):
    sent_emails = []

    def fake_send_email(destinatario, asunto, cuerpo_html, attachments=None):
        sent_emails.append(
            {
                "destinatario": destinatario,
                "asunto": asunto,
                "cuerpo_html": cuerpo_html,
            }
        )
        return True

    monkeypatch.setattr(
        "app.modules.auth.service.email_service.send_email",
        fake_send_email,
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": verified_user["email"],
            "password": verified_user["password"],
        },
    )

    assert response.status_code == 200
    assert sent_emails
    assert sent_emails[0]["destinatario"] == verified_user["email"]


def test_google_oauth_url(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "google-secret")

    response = client.get(
        "/api/v1/auth/oauth/google/url",
        params={"redirect_uri": "http://localhost:3000/oauth/google"},
    )

    assert response.status_code == 200
    assert "accounts.google.com" in response.json()["authorization_url"]
    assert "code_challenge_method=S256" in response.json()["authorization_url"]
    assert response.json()["state"]
    assert response.json()["code_verifier"]


def test_google_oauth_callback_creates_user(client, monkeypatch):
    email = f"oauth_{uuid.uuid4().hex[:8]}@example.com"

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "google-secret")

    url_response = client.get(
        "/api/v1/auth/oauth/google/url",
        params={"redirect_uri": "http://localhost:3000/oauth/google"},
    )

    class FakeResponse:
        def __init__(self, data, status_code=200):
            self._data = data
            self.status_code = status_code

        def json(self):
            return self._data

    def fake_post(*args, **kwargs):
        assert kwargs["data"]["code_verifier"] == url_response.json()["code_verifier"]
        return FakeResponse({"access_token": "provider-access-token"})

    def fake_get(*args, **kwargs):
        return FakeResponse(
            {
                "email": email,
                "given_name": "Google",
                "family_name": "User",
                "email_verified": True,
            }
        )

    monkeypatch.setattr("app.modules.auth.oauth_service.requests.post", fake_post)
    monkeypatch.setattr("app.modules.auth.oauth_service.requests.get", fake_get)

    response = client.post(
        "/api/v1/auth/oauth/google/callback",
        json={
            "code": "auth-code",
            "state": url_response.json()["state"],
            "code_verifier": url_response.json()["code_verifier"],
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["user"]["email"] == email


def test_oauth_url_rejects_unsupported_provider(client):
    response = client.get(
        "/api/v1/auth/oauth/github/url",
        params={"redirect_uri": "http://localhost:3000/oauth/github"},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "OAuth provider is not supported"


def test_oauth_url_requires_provider_config(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", None)
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", None)

    response = client.get(
        "/api/v1/auth/oauth/google/url",
        params={"redirect_uri": "http://localhost:3000/oauth/google"},
    )

    assert response.status_code == 500
    assert response.json()["message"] == "google OAuth is not configured"


def test_oauth_callback_rejects_invalid_state(client, monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "google-client")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "google-secret")

    response = client.post(
        "/api/v1/auth/oauth/google/callback",
        json={"code": "auth-code", "state": "invalid-state"},
    )

    assert response.status_code == 400
    assert response.json()["message"] == "OAuth state is invalid"
