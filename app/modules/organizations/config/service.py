from fastapi import HTTPException
from app.core.utils import now_colombia
from app.modules.organizations.config import repository


def get_or_create_config(db, organization_id: int):
    config = repository.get_by_organization(db, organization_id)

    if not config:
        config = repository.create_config(
            db,
            {
                "organization_id": organization_id,
                "session_mode": "MULTI",
                "max_sessions": 3,
                "created_at": now_colombia(),
                "updated_at": now_colombia(),
            }
        )

    return config


def update_session_config(db, organization_id: int, data):
    config = get_or_create_config(db, organization_id)

    update_data = data.model_dump(exclude_unset=True)

    # ðŸ”¥ validaciÃ³n
    if update_data.get("session_mode") == "LIMITED":
        if not update_data.get("max_sessions"):
            raise HTTPException(
                status_code=400,
                detail="max_sessions is required for LIMITED mode"
            )

    update_data["updated_at"] = now_colombia()

    return repository.update_config(db, config, update_data)
