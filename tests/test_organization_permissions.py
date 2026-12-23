import uuid

import pytest

from app.modules.organization_users import repository as org_user_repository


def _register(client, db_session):
    """Create a verified user and return its id and auth headers."""
    from app.modules.users import repository as user_repository

    email = f"perm_{uuid.uuid4().hex[:8]}@example.com"
    ip = {"x-forwarded-for": f"10.1.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}"}
    created = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Perm",
            "apellido": "User",
            "correo": email,
            "correo_alterno": email,
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "tipo_persona": "Natural",
        },
        headers=ip,
    )
    assert created.status_code == 200

    user = user_repository.obtener_por_correo(db_session, email)
    user.is_verified = True
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
        headers=ip,
    ).json()

    return user.id, {"Authorization": f"Bearer {login['access_token']}"}


def _create_organization(client, headers):
    response = client.post(
        "/api/v1/organizations/",
        json={
            "business_name": f"Perm Org {uuid.uuid4().hex[:8]}",
            "type_id": 1,
            "tax_id": f"perm-{uuid.uuid4().hex[:8]}",
            "admin_email": f"perm_{uuid.uuid4().hex[:8]}@example.com",
        },
        headers=headers,
    )

    assert response.status_code == 200
    return response.json()


def _role_id(db_session, name):
    return org_user_repository.get_role_by_name(db_session, name).id


def _add_member(client, db_session, organization, headers, user_id, role):
    return client.post(
        f"/api/v1/organizations/{organization['id']}/users",
        json={"user_id": user_id, "role": _role_id(db_session, role)},
        headers=headers,
    )


def test_creator_becomes_organization_admin(client, db_session):
    owner_id, owner = _register(client, db_session)
    organization = _create_organization(client, owner)

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/users", headers=owner
    )

    assert response.status_code == 200
    assert response.json()[0]["user_id"] == owner_id
    assert response.json()[0]["role"] == _role_id(db_session, "ADMIN")


def test_outsider_cannot_access_organization(client, db_session):
    _, owner = _register(client, db_session)
    _, outsider = _register(client, db_session)
    organization = _create_organization(client, owner)
    by_tax_id = f"/api/v1/organizations/{organization['tax_id']}"

    assert client.get(by_tax_id, headers=outsider).status_code == 403
    assert client.put(
        by_tax_id, json={"address": "x"}, headers=outsider
    ).status_code == 403
    assert client.get(
        f"/api/v1/organizations/{organization['id']}/users", headers=outsider
    ).status_code == 403


@pytest.mark.parametrize("actor_role", ["ADMIN", "MANAGER"])
def test_organization_roles_cannot_grant_super_admin(client, db_session, actor_role):
    _, owner = _register(client, db_session)
    actor_id, actor = _register(client, db_session)
    target_id, _ = _register(client, db_session)
    organization = _create_organization(client, owner)
    _add_member(client, db_session, organization, owner, actor_id, actor_role)

    response = _add_member(
        client, db_session, organization, actor, target_id, "SUPER_ADMIN"
    )

    assert response.status_code == 403


def test_manager_cannot_manage_admins(client, db_session):
    owner_id, owner = _register(client, db_session)
    manager_id, manager = _register(client, db_session)
    target_id, _ = _register(client, db_session)
    organization = _create_organization(client, owner)
    _add_member(client, db_session, organization, owner, manager_id, "MANAGER")
    members = f"/api/v1/organizations/{organization['id']}/users"

    grant = _add_member(client, db_session, organization, manager, target_id, "ADMIN")
    remove = client.delete(f"{members}/{owner_id}", headers=manager)

    assert grant.status_code == 403
    assert remove.status_code == 403


def test_admin_can_remove_member(client, db_session):
    _, owner = _register(client, db_session)
    member_id, _ = _register(client, db_session)
    organization = _create_organization(client, owner)
    _add_member(client, db_session, organization, owner, member_id, "VIEWER")

    response = client.delete(
        f"/api/v1/organizations/{organization['id']}/users/{member_id}",
        headers=owner,
    )

    assert response.status_code == 200
