import uuid

from app.modules.token.model import Token
from app.modules.users import repository as user_repository
from app.modules.users.service import verify_password


def _user_payload(prefix="user"):
    unique = uuid.uuid4().hex[:8]
    return {
        "nombre": "Test",
        "apellido": "User",
        "correo": f"{prefix}_{unique}@example.com",
        "correo_alterno": f"alt_{prefix}_{unique}@example.com",
        "celular": "3001234567",
        "fecha_nacimiento": "1990-01-01",
        "password": "Password123",
        "status_id": 1,
        "tipo_persona": "Natural",
    }


def test_create_user(client):
    payload = _user_payload("create")

    response = client.post("/api/v1/users/", json=payload)

    assert response.status_code in [200, 201]


def test_create_user_rejects_duplicate_email(client):
    payload = _user_payload("duplicate")

    first_response = client.post("/api/v1/users/", json=payload)
    second_response = client.post("/api/v1/users/", json=payload)

    assert first_response.status_code in [200, 201]
    assert second_response.status_code == 400
    assert second_response.json()["message"] == "Email is already registered"


def test_delete_user(client, auth_headers):
    create_payload = _user_payload("delete")

    create_response = client.post("/api/v1/users/", json=create_payload)

    usuario_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/users/{usuario_id}", headers=auth_headers)

    assert response.status_code == 200


def test_get_created_user(client, auth_headers):
    create_payload = _user_payload("get")

    create_response = client.post("/api/v1/users/", json=create_payload)

    usuario_id = create_response.json()["id"]

    response = client.get(f"/api/v1/users/{usuario_id}", headers=auth_headers)

    assert response.status_code == 200


def test_update_user(client, auth_headers):
    create_payload = _user_payload("update")
    create_response = client.post("/api/v1/users/", json=create_payload)
    usuario_id = create_response.json()["id"]

    response = client.put(
        f"/api/v1/users/{usuario_id}",
        json={
            "nombre": "Updated",
            "apellido": "User",
            "celular": "3007654321",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["nombre"] == "Updated"
    assert response.json()["celular"] == "3007654321"


def test_update_user_not_found(client, auth_headers):
    response = client.put(
        "/api/v1/users/99999999",
        json={"nombre": "Missing"},
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json()["message"] == "User not found"


def test_reset_password_invalid_token(client):
    response = client.post(
        "/api/v1/users/reset-password",
        json={"token": "fake", "new_password": "Password123"},
    )

    assert response.status_code == 400


def test_reset_password_success(client, verified_user, db_session):
    forgot_response = client.post(
        "/api/v1/users/forgot-password",
        json={"email": verified_user["email"]},
    )
    assert forgot_response.status_code == 200

    token = (
        db_session.query(Token)
        .filter(
            Token.usuario_id == verified_user["id"],
            Token.tipo == "RESET_PASSWORD",
            Token.usado.is_(False),
        )
        .order_by(Token.id.desc())
        .first()
    )
    assert token is not None

    response = client.post(
        "/api/v1/users/reset-password",
        json={
            "token": token.token,
            "new_password": "NewPassword123",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Password updated successfully"

    db_session.refresh(token)
    user = user_repository.obtener_por_id(db_session, verified_user["id"])
    assert token.usado is True
    assert verify_password("NewPassword123", user.password_hash)


def test_forgot_password_missing_email_is_generic(client):
    response = client.post(
        "/api/v1/users/forgot-password",
        json={"email": "missing@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "If the email exists, a link will be sent"


def test_resend_verification_missing_email_is_generic(client):
    response = client.post(
        "/api/v1/users/resend-verification",
        json={"email": "missing@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "If the email exists, a new link will be sent"


def test_resend_verification_verified_user(client, verified_user):
    response = client.post(
        "/api/v1/users/resend-verification",
        json={"email": verified_user["email"]},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Email is already verified"


def test_confirm_email_invalid_token(client):
    response = client.get("/api/v1/users/confirm-email" "?token=fake")

    assert response.status_code == 400
