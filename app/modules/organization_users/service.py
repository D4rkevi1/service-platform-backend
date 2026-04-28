from fastapi import HTTPException

from app.core.utils import now_colombia
from app.modules.auditoria import service as audit_service
from app.modules.organization_users import repository
from app.modules.organizations import repository as org_repository
from app.modules.users import repository as user_repository


def add_user_to_organization(
    db,
    organization_id: int,
    data,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    organization = org_repository.get_organization_by_id(db, organization_id)

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    user = user_repository.obtener_por_id(db, data.user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    existing = repository.get_membership(db, organization_id, data.user_id)

    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=400,
                detail="User already belongs to organization",
            )

        existing.is_active = True
        existing.role = data.role
        existing.date_modified = now_colombia()

        return repository.update_membership(db, existing)

    user_organization = {
        "organization_id": organization_id,
        "user_id": data.user_id,
        "role": data.role,
        "is_active": True,
        "date_created": now_colombia(),
        "date_modified": now_colombia(),
    }

    membership = repository.create_membership(db, user_organization)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="organization_users",
        tabla="tbl_organization_users",
        accion="USER_ORGANIZATION_CREATED",
        usuario=membership.id,
        datos_anteriores=None,
        datos_nuevos=user_organization,
        detalle=f"User {user.correo} added to organization {organization.business_name}",
        usuario_id=None,
        ip_address=ip_address,
        request_id=request_id,
    )

    return membership


def list_users_of_organization(db, organization_id: int):
    return repository.list_users_by_organization(db, organization_id)


def remove_user_from_organization(
    db,
    organization_id: int,
    user_id: int,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    membership = repository.get_membership(db, organization_id, user_id)

    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")

    membership.is_active = False
    membership.date_modified = now_colombia()

    organization = org_repository.get_organization_by_id(db, organization_id)
    user = user_repository.obtener_por_id(db, user_id)

    membership_remove = repository.update_membership(db, membership)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="organization_users",
        tabla="tbl_organization_users",
        accion="USER_ORGANIZATION_REMOVE",
        usuario=membership.id,
        datos_anteriores=membership,
        datos_nuevos=membership_remove,
        detalle=f"User {user.correo} removed from organization {organization.business_name}",
        usuario_id=None,
        ip_address=ip_address,
        request_id=request_id,
    )

    return membership_remove
