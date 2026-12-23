from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.organization_users import repository as org_user_repository
from app.modules.users import repository as user_repository
from app.modules.users.model import User

ACTIVE_STATUS_ID = 1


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


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    user = user_repository.obtener_por_id(db, get_current_user_id(request))

    if not user or user.status_id != ACTIVE_STATUS_ID:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return user


def require_platform_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_platform_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform administrator required",
        )

    return user


def require_self_or_platform_admin(
    user_id: int,
    user: User = Depends(get_current_user),
) -> User:
    if user.id != user_id and not user.is_platform_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    return user


def check_organization_role(
    db: Session,
    organization_id: int,
    user: User,
    *allowed_roles: str,
):
    """Return the caller's membership (None for a platform admin without one)."""
    result = org_user_repository.get_active_membership_with_role(
        db,
        organization_id,
        user.id,
    )

    if user.is_platform_admin:
        return result[0] if result else None

    if not result:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization membership required",
        )

    membership, role = result
    role_name = role.role.upper()

    if role_name == "SUPER_ADMIN" or role_name in allowed_roles:
        return membership

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient organization permissions",
    )


def require_organization_roles(*allowed_roles: str):
    normalized_roles = {role.upper() for role in allowed_roles}

    def dependency(
        organization_id: int,
        user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        return check_organization_role(db, organization_id, user, *normalized_roles)

    return dependency
