import uuid


def _organization_payload(tax_id: str | None = None):
    return {
        "business_name": f"Org {uuid.uuid4().hex[:8]}",
        "type_id": 1,
        "tax_id": tax_id or f"2364546541{uuid.uuid4().hex[:4]}",
        "admin_email": f"org_{uuid.uuid4().hex[:8]}@example.com",
        "phone": "3001234567",
        "address": "Calle 123",
    }


def _user_payload(prefix="normal_user"):
    unique = uuid.uuid4().hex[:8]
    return {
        "nombre": "Normal",
        "apellido": "User",
        "correo": f"{prefix}_{unique}@example.com",
        "correo_alterno": f"alt_{prefix}_{unique}@example.com",
        "celular": "3001234567",
        "fecha_nacimiento": "1990-01-01",
        "password": "Password123",
        "status_id": 1,
        "tipo_persona": "Natural",
    }


def _create_verified_user(client, db_session, prefix="normal_user"):
    from app.core.utils import now_colombia
    from app.modules.users import repository as user_repository

    payload = _user_payload(prefix)
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code in [200, 201]

    user = user_repository.obtener_por_correo(db_session, payload["correo"])
    user.is_verified = True
    user.date_verified = now_colombia()
    db_session.commit()

    return {
        "email": payload["correo"],
        "password": payload["password"],
    }


def test_create_organization_with_large_tax_id(client, auth_headers):
    payload = _organization_payload()

    response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code in [200, 201]
    assert response.json()["tax_id"] == payload["tax_id"]
    assert response.json()["phone"] == "3001234567"


def test_create_organization_requires_blackadia_platform_role(client, verified_user):
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": verified_user["email"],
            "password": verified_user["password"],
        },
    )
    assert login_response.status_code == 200

    response = client.post(
        "/api/v1/organizations/",
        json=_organization_payload(),
        headers={"Authorization": f"Bearer {login_response.json()['access_token']}"},
    )

    assert response.status_code == 403
    assert response.json()["message"] == "Platform membership required"


def test_get_organization_by_tax_id(client, auth_headers):
    payload = _organization_payload()

    create_response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert create_response.status_code in [200, 201]

    response = client.get(
        f"/api/v1/organizations/{payload['tax_id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["tax_id"] == payload["tax_id"]


def test_update_organization(client, auth_headers):
    payload = _organization_payload()

    create_response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )

    assert create_response.status_code in [200, 201]

    response = client.put(
        f"/api/v1/organizations/{payload['tax_id']}",
        json={
            "business_name": "Updated Org",
            "phone": "3109998888",
            "address": "Carrera 45",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["business_name"] == "Updated Org"
    assert response.json()["phone"] == "3109998888"


def test_update_organization_requires_blackadia_platform_role(
    client,
    auth_headers,
    db_session,
):
    payload = _organization_payload()
    create_response = client.post(
        "/api/v1/organizations/",
        json=payload,
        headers=auth_headers,
    )
    assert create_response.status_code in [200, 201]

    normal_user = _create_verified_user(client, db_session, "blocked_update")

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": normal_user["email"],
            "password": normal_user["password"],
        },
    )
    assert login_response.status_code == 200

    response = client.put(
        f"/api/v1/organizations/{payload['tax_id']}",
        json={"business_name": "Blocked Org Update"},
        headers={"Authorization": f"Bearer {login_response.json()['access_token']}"},
    )

    assert response.status_code == 403
    assert response.json()["message"] == "Platform membership required"


def test_create_organization_duplicate_tax_id(client, auth_headers):
    tax_id = f"2364546541{uuid.uuid4().hex[:4]}"

    first_response = client.post(
        "/api/v1/organizations/",
        json=_organization_payload(tax_id),
        headers=auth_headers,
    )

    assert first_response.status_code in [200, 201]

    response = client.post(
        "/api/v1/organizations/",
        json=_organization_payload(tax_id),
        headers=auth_headers,
    )

    assert response.status_code == 400
    assert response.json()["message"] == "The organization already exists"


def test_get_organization_not_found(client, auth_headers):
    response = client.get(
        "/api/v1/organizations/missing-tax-id",
        headers=auth_headers,
    )

    assert response.status_code == 404
