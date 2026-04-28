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
