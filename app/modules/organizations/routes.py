from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.dependencies import check_organization_role, get_current_user, get_db
from app.core.utils import get_client_ip
from app.modules.organizations import service
from app.modules.organizations.schema import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.modules.users.model import User

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("/", response_model=OrganizationResponse)
def create_organization(
    data: OrganizationCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    return service.create_organization(db, data, user.id, ip_cliente, request_id)


@router.get("/{tax_id}", response_model=OrganizationResponse)
def get_organization(
    tax_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    organization = service.search_organization(db, tax_id)

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    check_organization_role(
        db, organization.id, user, "ADMIN", "MANAGER", "AUDITOR", "VIEWER"
    )

    return organization


@router.put("/{tax_id}", response_model=OrganizationResponse)
def update_organization(
    tax_id: str,
    data: OrganizationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    existing = service.search_organization(db, tax_id)

    if not existing:
        raise HTTPException(status_code=404, detail="Organization not found")

    check_organization_role(db, existing.id, user, "ADMIN", "MANAGER")

    organization = service.update_organization(db, tax_id, data, ip_cliente, request_id)

    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    return organization
