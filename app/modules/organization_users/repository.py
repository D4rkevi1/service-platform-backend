from app.modules.organization_users.model import OrganizationRole, OrganizationUser


def create_membership(db, data: dict):
    membership = OrganizationUser(**data)

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


def get_role_by_name(db, name: str):
    return db.query(OrganizationRole).filter(OrganizationRole.role == name).first()


def get_role_by_id(db, role_id: int):
    return db.query(OrganizationRole).filter(OrganizationRole.id == role_id).first()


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
        .filter(
            OrganizationUser.user_id == user_id,
            OrganizationUser.is_active.is_(True),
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
