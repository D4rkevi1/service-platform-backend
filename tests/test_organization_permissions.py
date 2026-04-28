import uuid

from app.core.utils import now_colombia
from app.modules.organization_users.model import OrganizationRole, OrganizationUser


def _create_organization(client, auth_headers):
    response = client.post(
        "/api/v1/organizations/",
        json={
            "business_name": f"Perm Org {uuid.uuid4().hex[:8]}",
            "type_id": 1,
            "tax_id": f"perm-{uuid.uuid4().hex[:8]}",
            "admin_email": f"perm_{uuid.uuid4().hex[:8]}@example.com",
            "phone": "3001234567",
            "address": "Calle permisos",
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


def test_organization_users_requires_membership(client, auth_headers):
    organization = _create_organization(client, auth_headers)

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/users",
        headers=auth_headers,
    )

    assert response.status_code == 403
    assert response.json()["message"] == "Organization membership required"


def test_organization_users_allows_admin_membership(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)

    membership = OrganizationUser(
        organization_id=organization["id"],
        user_id=auth_session["user"]["id"],
        role=_get_admin_role_id(db_session),
        is_active=True,
        date_created=now_colombia(),
        date_modified=now_colombia(),
    )
    db_session.add(membership)
    db_session.commit()

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/users",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()[0]["user_id"] == auth_session["user"]["id"]
