from fastapi import HTTPException
from app.modules.auditoria import service as audit_service
from app.core.utils import (
    now_colombia
)
from app.modules.organizations import (
    repository
)
from app.modules.organization_users import repository as org_user_repository


def create_organization(
    db,
    data,
    creator_user_id: int,
    ip_address: str | None = None, request_id: str | None = None
):
    existing_organization = (
        repository
        .get_organization_by_tax_id(
            db,
            data.tax_id
        )
    )

    if existing_organization:
        raise HTTPException(
            status_code=400,
            detail=(
                "The organization "
                "already exists"
            )
        )

    organization_data = {
        "business_name": data.business_name,
        "type_id": data.type_id,
        "tax_id": data.tax_id,
        "admin_email": data.admin_email,
        "phone": data.phone,
        "address": data.address,
        "date_created": now_colombia(),
        "date_modified": now_colombia()
    }

    organization = repository.create_organization(
                        db,
                        organization_data
                    )

    # quien crea la organizacion queda como su administrador
    org_user_repository.create_membership(
        db,
        {
            "organization_id": organization.id,
            "user_id": creator_user_id,
            "role": org_user_repository.get_role_by_name(db, "ADMIN").id,
            "is_active": True,
            "date_created": now_colombia(),
            "date_modified": now_colombia(),
        },
    )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="organization_",
        tabla="tbl_organization_",
        accion="ORGANIZATION_CREATE",
        usuario=organization.id,
        datos_anteriores=None,
        datos_nuevos=organization_data,
        detalle=f"Organization {organization.business_name} created successfully",
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return organization


def search_organization(db, tax_id: str):
    return repository.get_organization_by_tax_id(db, tax_id)


def update_organization(
    db,
    tax_id: str,
    data,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    organization = repository.get_organization_by_tax_id(db, tax_id)

    if not organization:
        return None

    # 📸 snapshot antes del cambio
    datos_anteriores = {
        "business_name": organization.business_name,
        "type_id": organization.type_id,
        "tax_id": organization.tax_id,
        "admin_email": organization.admin_email,
        "phone": organization.phone,
        "address": organization.address,
        "date_created": organization.date_created,
        "date_modified": organization.date_modified,
    }

    # 🔥 solo campos enviados
    datos_actualizar = data.model_dump(exclude_unset=True, exclude_none=True)

    # 🕒 auditoría de modificación
    datos_actualizar["date_modified"] = now_colombia()

    # 💾 update real
    update_organization = repository.update_organization(db, organization, datos_actualizar)

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="organization",
        tabla="tbl_organizations",
        accion="UPDATE_ORGANIZATION",
        usuario=organization.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_actualizar,
        detalle=(
            f"Organization {organization.business_name}, "
            f"{organization.tax_id} updated"
        ),
        usuario_id=None,  # pendiente cuando hagamos el login
        ip_address=ip_address,
        request_id=request_id,
    )

    return update_organization
