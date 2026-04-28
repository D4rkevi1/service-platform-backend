from app.modules.organizations.config.model import ClientConfig


def get_by_organization(db, organization_id: int):
    return (
        db.query(ClientConfig)
        .filter(ClientConfig.organization_id == organization_id)
        .first()
    )


def create_config(db, data: dict):
    config = ClientConfig(**data)
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


def update_config(db, config, data: dict):
    for key, value in data.items():
        setattr(config, key, value)

    db.commit()
    db.refresh(config)
    return config
