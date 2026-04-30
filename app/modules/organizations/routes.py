from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_platform_roles
from app.core.utils import get_client_ip
from app.modules.organizations import service
from app.modules.organizations.schema import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("/", response_model=OrganizationResponse)
def create_organization(
    data: OrganizationCreate,
    request: Request,
    db: Session = Depends(get_db),
    _platform_membership=Depends(require_platform_roles("SUPER_ADMIN", "COMERCIAL")),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    return service.create_organization(db, data, ip_cliente, request_id)


@router.get("/{tax_id}", response_model=OrganizationResponse)
def get_organization(tax_id: str, db: Session = Depends(get_db)):
    organization = service.search_organization(db, tax_id)

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    return organization


@router.put("/{tax_id}", response_model=OrganizationResponse)
def update_organization(
    tax_id: str,
    data: OrganizationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    _platform_membership=Depends(require_platform_roles("SUPER_ADMIN", "OPERACIONES")),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    organization = service.update_organization(db, tax_id, data, ip_cliente, request_id)

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    return organization
