import uuid


def test_create_user(client):
    unique_email = f"test_{uuid.uuid4().hex[:8]}" "@example.com"

    payload = {
        "nombre": "Jhon",
        "apellido": "Alvarez",
        "correo": unique_email,
        "correo_alterno": (f"alt_{uuid.uuid4().hex[:8]}" "@example.com"),
        "celular": "3001234567",
        "fecha_nacimiento": "1990-01-01",
        "user": (f"user_{uuid.uuid4().hex[:6]}"),
        "password": "Password123",
        "status_id": 1,
        "tipo_persona": "Natural",
    }

    response = client.post("/api/v1/users/", json=payload)

    assert response.status_code in [200, 201]


def test_delete_user(client, admin_headers):
    unique_email = f"del_{uuid.uuid4().hex[:8]}" "@example.com"

    create_payload = {
        "nombre": "Delete",
        "apellido": "User",
        "correo": unique_email,
        "correo_alterno": (f"alt_{uuid.uuid4().hex[:8]}" "@example.com"),
        "celular": "3001234567",
        "fecha_nacimiento": "1990-01-01",
        "user": (f"user_{uuid.uuid4().hex[:6]}"),
        "password": "Password123",
        "status_id": 1,
        "tipo_persona": "Natural",
    }

    create_response = client.post("/api/v1/users/", json=create_payload)

    usuario_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/users/{usuario_id}", headers=admin_headers)

    assert response.status_code == 200


def test_get_created_user(client, admin_headers):
    unique_email = f"get_{uuid.uuid4().hex[:8]}" "@example.com"

    create_payload = {
        "nombre": "Buscar",
        "apellido": "Usuario",
        "correo": unique_email,
        "correo_alterno": (f"alt_{uuid.uuid4().hex[:8]}" "@example.com"),
        "celular": "3001234567",
        "fecha_nacimiento": "1990-01-01",
        "user": (f"user_{uuid.uuid4().hex[:6]}"),
        "password": "Password123",
        "status_id": 1,
        "tipo_persona": "Natural",
    }

    create_response = client.post("/api/v1/users/", json=create_payload)

    usuario_id = create_response.json()["id"]

    response = client.get(f"/api/v1/users/{usuario_id}", headers=admin_headers)

    assert response.status_code == 200


def test_reset_password_invalid_token(client):
    response = client.post(
        "/api/v1/users/reset-password",
        json={"token": "fake", "new_password": "Password123"},
    )

    assert response.status_code == 400


def test_confirm_email_invalid_token(client):
    response = client.get("/api/v1/users/confirm-email" "?token=fake")

    assert response.status_code == 400
