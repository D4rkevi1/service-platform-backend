from app.modules.organizations.model import (
    Organization
)


def create_organization(
    db,
    organization_data: dict
):
    organization = Organization(
        **organization_data
    )

    db.add(
        organization
    )

    db.commit()
    db.refresh(
        organization
    )

    return organization


def get_organization_by_tax_id(
    db,
    tax_id: str
):
    return (
        db.query(
            Organization
        )
        .filter(
            Organization.tax_id
            == tax_id
        )
        .first()
    )


def get_organization_by_id(
    db,
    organization_id: int
):
    return (
        db.query(
            Organization
        )
        .filter(
            Organization.id
            == organization_id
        )
        .first()
    )


def update_organization(db, tax_id, datos: dict):
    for key, value in datos.items():
        setattr(tax_id, key, value)

    db.commit()
    db.refresh(tax_id)

    return tax_id
