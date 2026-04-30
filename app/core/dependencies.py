from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.organization_users import repository as org_user_repository


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user_id(request: Request) -> int:
    user_id = getattr(request.state, "usuario_id", None)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return int(user_id)


def require_organization_roles(*allowed_roles: str):
    normalized_roles = {role.upper() for role in allowed_roles}

    def dependency(
        organization_id: int,
        request: Request,
        db: Session = Depends(get_db),
    ):
        user_id = get_current_user_id(request)
        result = org_user_repository.get_active_membership_with_role(
            db,
            organization_id,
            user_id,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Organization membership required",
            )

        membership, role = result
        role_name = role.role.upper()

        if role_name == "SUPER_ADMIN" or role_name in normalized_roles:
            return membership

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient organization permissions",
        )

    return dependency


def require_platform_roles(*allowed_roles: str):
    normalized_roles = {role.upper() for role in allowed_roles}

    def dependency(
        request: Request,
        db: Session = Depends(get_db),
    ):
        user_id = get_current_user_id(request)
        result = org_user_repository.get_active_platform_membership_with_role(
            db,
            user_id,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Platform membership required",
            )

        membership, role, _organization = result
        role_name = role.role.upper()

        if role_name == "SUPER_ADMIN" or role_name in normalized_roles:
            return membership

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient platform permissions",
        )

    return dependency
