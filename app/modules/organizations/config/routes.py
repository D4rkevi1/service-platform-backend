from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_organization_roles
from app.modules.organizations.config import service
from app.modules.organizations.config.schema import (
    SessionConfigRequest,
    SessionConfigResponse,
)

router = APIRouter(prefix="/organizations", tags=["Organization Config"])


@router.get("/{organization_id}/config", response_model=SessionConfigResponse)
def get_config(
    organization_id: int,
    db: Session = Depends(get_db),
    _membership=Depends(
        require_organization_roles("ADMIN", "MANAGER", "AUDITOR", "VIEWER")
    ),
):
    return service.get_or_create_config(db, organization_id)


@router.patch("/{organization_id}/config", response_model=SessionConfigResponse)
def update_config(
    organization_id: int,
    data: SessionConfigRequest,
    db: Session = Depends(get_db),
    _membership=Depends(require_organization_roles("ADMIN", "MANAGER")),
):
    return service.update_session_config(db, organization_id, data)
