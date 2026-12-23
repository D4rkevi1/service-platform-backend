from app.modules.users import repository as user_repository

from test_organization_permissions import _register


def test_regular_user_cannot_touch_other_accounts(client, db_session):
    _, attacker = _register(client, db_session)
    victim_id, _ = _register(client, db_session)
    victim = f"/api/v1/users/{victim_id}"

    assert client.get("/api/v1/users/", headers=attacker).status_code == 403
    assert client.get(victim, headers=attacker).status_code == 403
    assert client.put(victim, json={"nombre": "Hack"}, headers=attacker).status_code == 403
    assert client.delete(victim, headers=attacker).status_code == 403
    assert client.delete(f"{victim}/profile-photo", headers=attacker).status_code == 403


def test_user_can_manage_own_account(client, db_session):
    user_id, headers = _register(client, db_session)
    own = f"/api/v1/users/{user_id}"

    assert client.get(own, headers=headers).status_code == 200
    assert client.put(own, json={"nombre": "Nuevo"}, headers=headers).status_code == 200


def test_platform_admin_can_list_users(client, admin_headers):
    assert client.get("/api/v1/users/", headers=admin_headers).status_code == 200


def test_regular_user_cannot_send_email(client, auth_headers):
    response = client.post(
        "/api/v1/notifications/send-email",
        data={"recipients": "a@example.com", "subject": "s", "html_body": "b"},
        headers=auth_headers,
    )

    assert response.status_code == 403


def test_deactivated_user_loses_access(client, db_session):
    user_id, headers = _register(client, db_session)
    user_repository.actualizar(
        db_session, user_repository.obtener_por_id(db_session, user_id), {"status_id": 2}
    )

    assert client.get(f"/api/v1/users/{user_id}", headers=headers).status_code == 401


def test_registration_ignores_requested_status(client, db_session):
    email = "status_choice@example.com"
    response = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Status",
            "apellido": "User",
            "correo": email,
            "correo_alterno": email,
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "status_id": 2,
            "tipo_persona": "Natural",
        },
    )

    assert response.status_code == 200
    assert response.json()["status_id"] == 1
