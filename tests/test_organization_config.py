import uuid

from app.core.utils import now_colombia
from app.modules.organization_users.model import OrganizationRole, OrganizationUser


def _create_organization(client, auth_headers):
    response = client.post(
        "/api/v1/organizations/",
        json={
            "business_name": f"Config Org {uuid.uuid4().hex[:8]}",
            "type_id": 1,
            "tax_id": f"cfg-{uuid.uuid4().hex[:8]}",
            "admin_email": f"cfg_{uuid.uuid4().hex[:8]}@example.com",
            "phone": "3001234567",
            "address": "Calle config",
        },
        headers=auth_headers,
    )

    assert response.status_code in [200, 201]
    return response.json()


def _get_role_id(db_session, role_name):
    role = (
        db_session.query(OrganizationRole)
        .filter(OrganizationRole.role == role_name)
        .first()
    )

    assert role is not None
    return role.id


def _grant_membership(db_session, organization_id, user_id, role_name):
    membership = OrganizationUser(
        organization_id=organization_id,
        user_id=user_id,
        role=_get_role_id(db_session, role_name),
        is_active=True,
        date_created=now_colombia(),
        date_modified=now_colombia(),
    )
    db_session.add(membership)
    db_session.commit()
    return membership


def test_get_config_creates_default_for_admin(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    _grant_membership(
        db_session,
        organization["id"],
        auth_session["user"]["id"],
        "ADMIN",
    )

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/config",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["organization_id"] == organization["id"]
    assert response.json()["session_mode"] == "MULTI"
    assert response.json()["max_sessions"] == 3


def test_update_config_allows_limited_mode_with_max_sessions(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    _grant_membership(
        db_session,
        organization["id"],
        auth_session["user"]["id"],
        "ADMIN",
    )

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/config",
        json={
            "session_mode": "LIMITED",
            "max_sessions": 2,
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["session_mode"] == "LIMITED"
    assert response.json()["max_sessions"] == 2


def test_update_config_rejects_limited_without_max_sessions(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    _grant_membership(
        db_session,
        organization["id"],
        auth_session["user"]["id"],
        "ADMIN",
    )

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/config",
        json={"session_mode": "LIMITED"},
        headers=auth_headers,
    )

    assert response.status_code == 400
    assert response.json()["message"] == "max_sessions is required for LIMITED mode"


def test_viewer_can_get_config_but_cannot_update(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    _grant_membership(
        db_session,
        organization["id"],
        auth_session["user"]["id"],
        "VIEWER",
    )

    get_response = client.get(
        f"/api/v1/organizations/{organization['id']}/config",
        headers=auth_headers,
    )
    patch_response = client.patch(
        f"/api/v1/organizations/{organization['id']}/config",
        json={
            "session_mode": "SINGLE",
            "max_sessions": 1,
        },
        headers=auth_headers,
    )

    assert get_response.status_code == 200
    assert patch_response.status_code == 403
    assert patch_response.json()["message"] == "Insufficient organization permissions"
