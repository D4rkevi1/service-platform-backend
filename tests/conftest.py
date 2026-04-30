import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.main import app  # noqa: E402
from app.core.database import engine  # noqa: E402
from app.core.dependencies import get_db  # noqa: E402
from app.core.utils import now_colombia  # noqa: E402
from app.modules.notificaciones.model import NotificationTemplate  # noqa: E402
from app.modules.organization_users.model import OrganizationRole  # noqa: E402
from app.modules.organization_users.model import OrganizationUser  # noqa: E402
from app.modules.organizations.model import Organization  # noqa: E402
from app.modules.users.model import Parameter, Parameter_type_id  # noqa: E402
from app.modules.users import repository as user_repository  # noqa: E402


@pytest.fixture(autouse=True)
def mock_email_service(monkeypatch):
    def fake_enviar_correo(*args, **kwargs):
        return True

    monkeypatch.setattr(
        "app.modules.notificaciones.email_service.email_service.send_email",
        fake_enviar_correo,
    )


def _seed_reference_data(session):
    now = now_colombia()
    for data in [
        {
            "id": 1,
            "tipo": "estado_usuario",
            "codigo": "ACTIVO",
            "descripcion": "Usuario Activo",
        },
        {
            "id": 2,
            "tipo": "estado_usuario",
            "codigo": "INACTIVO",
            "descripcion": "Usuario Inactivo",
        },
        {
            "id": 4,
            "tipo": "web_home",
            "codigo": "http://localhost:3000",
            "descripcion": "Pagina principal",
        },
    ]:
        row = session.get(Parameter, data["id"]) or Parameter(id=data["id"])
        for key, value in data.items():
            setattr(row, key, value)
        row.creator_user = "test"
        row.date_created = row.date_created or now
        row.date_modified = now
        session.add(row)

    document_type = session.get(Parameter_type_id, 1) or Parameter_type_id(id=1)
    document_type.codigo = "NIT"
    document_type.descripcion = "NIT"
    document_type.creator_user = "test"
    document_type.date_created = document_type.date_created or now
    document_type.date_modified = now
    session.add(document_type)

    for data in [
        (1, "SUPER_ADMIN", "Control total"),
        (2, "ADMIN", "Administrador"),
        (3, "MANAGER", "Manager"),
        (6, "VIEWER", "Lectura"),
        (7, "AUDITOR", "Auditoria"),
    ]:
        role = session.get(OrganizationRole, data[0]) or OrganizationRole(id=data[0])
        role.role = data[1]
        role.Detalle = data[2]
        role.creator_user = "test"
        role.date_created = role.date_created or now
        role.date_modified = now
        session.add(role)

    for data in [
        (
            "VERIFY_EMAIL",
            "Verifica tu correo",
            "<p>Hola {{nombre}} <a href='{{link}}'>link</a></p>",
        ),
        (
            "LOGIN_ALERT",
            "Nuevo inicio de sesion detectado",
            "<p>Hola {{nombre}} {{fecha}} {{ip}}</p>",
        ),
        (
            "RESET_PASSWORD",
            "Recupera tu password",
            "<p>Hola {{nombre}} <a href='{{link}}'>link</a></p>",
        ),
        (
            "PASSWORD_CHANGED",
            "Password actualizado",
            "<p>Hola {{nombre}}</p>",
        ),
    ]:
        template = (
            session.query(NotificationTemplate)
            .filter(NotificationTemplate.codigo == data[0])
            .first()
        ) or NotificationTemplate(codigo=data[0])
        template.canal = "EMAIL"
        template.asunto = data[1]
        template.cuerpo_html = data[2]
        template.activo = True
        template.created_by = "test"
        template.date_created = template.date_created or now
        template.date_modified = now
        session.add(template)

    session.commit()


@pytest.fixture
def db_session(monkeypatch):
    connection = engine.connect()
    transaction = connection.begin()
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=connection,
    )
    session = testing_session_local()

    monkeypatch.setattr(
        "app.core.middleware.SessionLocal",
        testing_session_local,
    )
    _seed_reference_data(session)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    app.middleware_stack = None

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def verified_user(client, db_session):
    email = f"verified_{uuid.uuid4().hex[:8]}@example.com"
    password = "Password123"

    response = client.post(
        "/api/v1/users/",
        json={
            "nombre": "Verified",
            "apellido": "User",
            "correo": email,
            "correo_alterno": f"alt_{uuid.uuid4().hex[:8]}@example.com",
            "celular": "3001234567",
            "fecha_nacimiento": "1990-01-01",
            "password": password,
            "status_id": 1,
            "tipo_persona": "Natural",
        },
    )

    assert response.status_code in [200, 201]

    user = user_repository.obtener_por_correo(db_session, email)
    user.is_verified = True
    user.date_verified = now_colombia()
    db_session.commit()
    db_session.refresh(user)

    return {
        "id": user.id,
        "email": email,
        "password": password,
    }


@pytest.fixture
def auth_session(client, verified_user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": verified_user["email"],
            "password": verified_user["password"],
        },
        headers={"x-forwarded-for": f"127.0.0.{uuid.uuid4().int % 200 + 1}"},
    )

    assert response.status_code == 200

    return response.json()


@pytest.fixture
def auth_headers(auth_session, db_session):
    now = now_colombia()
    platform_org = (
        db_session.query(Organization)
        .filter(Organization.is_platform_owner.is_(True))
        .first()
    )

    if not platform_org:
        platform_org = Organization(
            business_name="Blackadia",
            type_id=1,
            tax_id=f"BLACKADIA-{uuid.uuid4().hex[:8]}",
            admin_email="admin@blackadia.local",
            phone="3000000000",
            address="Platform owner",
            is_active=True,
            is_platform_owner=True,
            date_created=now,
            date_modified=now,
        )
        db_session.add(platform_org)
        db_session.commit()
        db_session.refresh(platform_org)

    super_admin_role = (
        db_session.query(OrganizationRole)
        .filter(OrganizationRole.role == "SUPER_ADMIN")
        .first()
    )
    assert super_admin_role is not None

    membership = (
        db_session.query(OrganizationUser)
        .filter(
            OrganizationUser.organization_id == platform_org.id,
            OrganizationUser.user_id == auth_session["user"]["id"],
        )
        .first()
    )

    if not membership:
        membership = OrganizationUser(
            organization_id=platform_org.id,
            user_id=auth_session["user"]["id"],
            role=super_admin_role.id,
            is_active=True,
            date_created=now,
            date_modified=now,
        )
        db_session.add(membership)
    else:
        membership.role = super_admin_role.id
        membership.is_active = True
        membership.date_modified = now

    db_session.commit()

    return {"Authorization": f"Bearer {auth_session['access_token']}"}
