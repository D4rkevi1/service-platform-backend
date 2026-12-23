from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_user,
    get_db,
    require_organization_roles,
)
from app.core.utils import get_client_ip
from app.modules.organization_users import service
from app.modules.organization_users.schema import (
    OrganizationUserCreate,
    OrganizationUserResponse,
)
from app.modules.users.model import User

router = APIRouter(prefix="/organizations", tags=["Organization Users"])


@router.post(
    "/{organization_id}/users",
    response_model=OrganizationUserResponse,
)
def add_user_to_organization(
    organization_id: int,
    data: OrganizationUserCreate,
    request: Request,
    db: Session = Depends(get_db),
    _membership=Depends(require_organization_roles("ADMIN", "MANAGER")),
    actor: User = Depends(get_current_user),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    return service.add_user_to_organization(
        db,
        organization_id,
        data,
        actor,
        ip_cliente,
        request_id,
    )


@router.get(
    "/{organization_id}/users",
    response_model=list[OrganizationUserResponse],
)
def list_organization_users(
    organization_id: int,
    db: Session = Depends(get_db),
    _membership=Depends(
        require_organization_roles("ADMIN", "MANAGER", "AUDITOR", "VIEWER")
    ),
):
    return service.list_users_of_organization(db, organization_id)


@router.delete("/{organization_id}/users/{user_id}")
def remove_user_from_organization(
    organization_id: int,
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _membership=Depends(require_organization_roles("ADMIN", "MANAGER")),
    actor: User = Depends(get_current_user),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    service.remove_user_from_organization(
        db,
        organization_id,
        user_id,
        actor,
        ip_cliente,
        request_id,
    )

    return {"message": "User removed from organization"}
