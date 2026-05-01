from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user_id, get_db
from app.core.utils import get_client_ip
from app.modules.memory import service
from app.modules.memory.schema import (
    MemoryPersonCreate,
    MemoryPersonResponse,
    MemoryPlaceCreate,
    MemoryPlaceResponse,
)

router = APIRouter(prefix="/memory", tags=["Memory"])


@router.post("/people", response_model=MemoryPersonResponse)
def create_person(
    data: MemoryPersonCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return service.create_person(
        db,
        user_id=user_id,
        data=data,
        ip_address=get_client_ip(request),
        request_id=request.state.request_id,
    )


@router.get("/people", response_model=list[MemoryPersonResponse])
def list_people(
    limit: int = 20,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return service.list_people(db, user_id=user_id, limit=limit)


@router.post("/places", response_model=MemoryPlaceResponse)
def create_place(
    data: MemoryPlaceCreate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return service.create_place(
        db,
        user_id=user_id,
        data=data,
        ip_address=get_client_ip(request),
        request_id=request.state.request_id,
    )


@router.get("/places", response_model=list[MemoryPlaceResponse])
def list_places(
    limit: int = 20,
    db: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    return service.list_places(db, user_id=user_id, limit=limit)
