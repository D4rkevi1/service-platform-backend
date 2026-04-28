from app.modules.users import repository as user_repository


def test_database_rollback_creates_user(client):
    response = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Rollback",
            "apellido": "User",
            "correo": "rollback_check@example.com",
            "correo_alterno": "rollback_alt@example.com",
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": "Password123",
            "status_id": 1,
            "tipo_persona": "Natural",
        },
    )

    assert response.status_code in [200, 201]


def test_database_rollback_removed_previous_user(db_session):
    user = user_repository.obtener_por_correo(
        db_session,
        "rollback_check@example.com",
    )

    assert user is None
