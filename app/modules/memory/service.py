from app.modules.auditoria import service as audit_service
from app.modules.memory import repository


def create_person(
    db,
    *,
    user_id: int,
    data,
    ip_address: str | None,
    request_id: str | None,
):
    person = repository.create_person(db, user_id=user_id, data=data)
    audit_service._registrar_trazabilidad(
        db=db,
        modulo="memory",
        tabla="memory_people",
        accion="CREATE_MEMORY_PERSON",
        usuario=person.id,
        datos_anteriores=None,
        datos_nuevos={
            "name": person.name,
            "relationship": person.relationship,
            "confirmed_by_user": person.confirmed_by_user,
        },
        detalle="Confirmed person memory created",
        usuario_id=user_id,
        ip_address=ip_address,
        request_id=request_id,
    )
    return person


def list_people(db, *, user_id: int, limit: int = 20):
    bounded_limit = min(max(limit, 1), 50)
    return repository.list_people(db, user_id=user_id, limit=bounded_limit)


def create_place(
    db,
    *,
    user_id: int,
    data,
    ip_address: str | None,
    request_id: str | None,
):
    place = repository.create_place(db, user_id=user_id, data=data)
    audit_service._registrar_trazabilidad(
        db=db,
        modulo="memory",
        tabla="memory_places",
        accion="CREATE_MEMORY_PLACE",
        usuario=place.id,
        datos_anteriores=None,
        datos_nuevos={
            "name": place.name,
            "place_type": place.place_type,
            "city": place.city,
            "confirmed_by_user": place.confirmed_by_user,
        },
        detalle="Confirmed place memory created",
        usuario_id=user_id,
        ip_address=ip_address,
        request_id=request_id,
    )
    return place


def list_places(db, *, user_id: int, limit: int = 20):
    bounded_limit = min(max(limit, 1), 50)
    return repository.list_places(db, user_id=user_id, limit=bounded_limit)
