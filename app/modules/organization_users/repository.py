from app.modules.organization_users.model import OrganizationRole, OrganizationUser
from app.modules.organizations.model import Organization


def create_membership(db, data: dict):
    membership = OrganizationUser(**data)

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


def get_membership(db, organization_id: int, user_id: int):
    return (
        db.query(OrganizationUser)
        .filter(
            OrganizationUser.organization_id == organization_id,
            OrganizationUser.user_id == user_id,
        )
        .first()
    )


def list_users_by_organization(db, organization_id: int):
    return (
        db.query(OrganizationUser)
        .filter(
            OrganizationUser.organization_id == organization_id,
            OrganizationUser.is_active.is_(True),
        )
        .all()
    )


def update_membership(db, membership):
    db.commit()
    db.refresh(membership)
    return membership


def get_primary_membership_by_user(db, user_id: int):
    return (
        db.query(OrganizationUser)
        .join(Organization, OrganizationUser.organization_id == Organization.id)
        .filter(
            OrganizationUser.user_id == user_id,
            OrganizationUser.is_active.is_(True),
            Organization.is_platform_owner.is_(False),
        )
        .order_by(OrganizationUser.id.asc())
        .first()
    )


def get_active_membership_with_role(db, organization_id: int, user_id: int):
    return (
        db.query(OrganizationUser, OrganizationRole)
        .join(OrganizationRole, OrganizationUser.role == OrganizationRole.id)
        .filter(
            OrganizationUser.organization_id == organization_id,
            OrganizationUser.user_id == user_id,
            OrganizationUser.is_active.is_(True),
        )
        .first()
    )


def get_active_platform_membership_with_role(db, user_id: int):
    return (
        db.query(OrganizationUser, OrganizationRole, Organization)
        .join(OrganizationRole, OrganizationUser.role == OrganizationRole.id)
        .join(Organization, OrganizationUser.organization_id == Organization.id)
        .filter(
            OrganizationUser.user_id == user_id,
            OrganizationUser.is_active.is_(True),
            Organization.is_platform_owner.is_(True),
            Organization.is_active.is_(True),
        )
        .first()
    )
