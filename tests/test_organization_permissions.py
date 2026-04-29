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
    return _get_role_id(db_session, "ADMIN")


def _get_role_id(db_session, role_name):
    role = (
        db_session.query(OrganizationRole)
        .filter(OrganizationRole.role == role_name)
        .first()
    )

    assert role is not None
    return role.id


def _create_user(client, prefix="org_member"):
    response = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Member",
            "apellido": "User",
            "correo": f"{prefix}_{uuid.uuid4().hex[:8]}@example.com",
            "correo_alterno": f"alt_{prefix}_{uuid.uuid4().hex[:8]}@example.com",
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "status_id": 1,
            "tipo_persona": "Natural",
        },
    )

    assert response.status_code in [200, 201]
    return response.json()


def _grant_admin_membership(db_session, organization_id, user_id):
    membership = OrganizationUser(
        organization_id=organization_id,
        user_id=user_id,
        role=_get_admin_role_id(db_session),
        is_active=True,
        date_created=now_colombia(),
        date_modified=now_colombia(),
    )
    db_session.add(membership)
    db_session.commit()
    return membership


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

    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/users",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()[0]["user_id"] == auth_session["user"]["id"]


def test_add_user_to_organization_allows_admin(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    target_user = _create_user(client, "add_member")
    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    response = client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json={
            "user_id": target_user["id"],
            "role": _get_role_id(db_session, "VIEWER"),
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["organization_id"] == organization["id"]
    assert response.json()["user_id"] == target_user["id"]
    assert response.json()["is_active"] is True


def test_add_user_to_organization_rejects_duplicate_active_membership(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    target_user = _create_user(client, "dup_member")
    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    payload = {
        "user_id": target_user["id"],
        "role": _get_role_id(db_session, "VIEWER"),
    }

    first_response = client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json=payload,
        headers=auth_headers,
    )
    second_response = client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json=payload,
        headers=auth_headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["message"] == "User already belongs to organization"


def test_remove_user_from_organization_marks_membership_inactive(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    target_user = _create_user(client, "remove_member")
    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    add_response = client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json={
            "user_id": target_user["id"],
            "role": _get_role_id(db_session, "VIEWER"),
        },
        headers=auth_headers,
    )
    assert add_response.status_code == 200

    response = client.delete(
        f"/api/v1/organizations/{organization['id']}/users/{target_user['id']}",
        headers=auth_headers,
    )

    membership = (
        db_session.query(OrganizationUser)
        .filter(
            OrganizationUser.organization_id == organization["id"],
            OrganizationUser.user_id == target_user["id"],
        )
        .first()
    )

    assert response.status_code == 200
    assert response.json()["message"] == "User removed from organization"
    assert membership.is_active is False


def test_list_organization_users_omits_inactive_membership(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    target_user = _create_user(client, "inactive_member")
    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    add_response = client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json={
            "user_id": target_user["id"],
            "role": _get_role_id(db_session, "VIEWER"),
        },
        headers=auth_headers,
    )
    assert add_response.status_code == 200

    delete_response = client.delete(
        f"/api/v1/organizations/{organization['id']}/users/{target_user['id']}",
        headers=auth_headers,
    )
    assert delete_response.status_code == 200

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/users",
        headers=auth_headers,
    )
    listed_user_ids = {row["user_id"] for row in response.json()}

    assert response.status_code == 200
    assert target_user["id"] not in listed_user_ids
    assert auth_session["user"]["id"] in listed_user_ids


def test_remove_user_from_organization_not_found(
    client,
    auth_headers,
    auth_session,
    db_session,
):
    organization = _create_organization(client, auth_headers)
    _grant_admin_membership(db_session, organization["id"], auth_session["user"]["id"])

    response = client.delete(
        f"/api/v1/organizations/{organization['id']}/users/99999999",
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json()["message"] == "Membership not found"
