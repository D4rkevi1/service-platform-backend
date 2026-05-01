from sqlalchemy.orm import Session

from app.modules.memory.model import MemoryPerson, MemoryPlace


def create_person(db: Session, *, user_id: int, data) -> MemoryPerson:
    person = MemoryPerson(
        user_id=user_id,
        name=data.name,
        relationship=data.relationship,
        description=data.description,
        notes=data.notes,
        confirmed_by_user=True,
    )
    db.add(person)
    db.commit()
    db.refresh(person)
    return person


def list_people(db: Session, *, user_id: int, limit: int = 20) -> list[MemoryPerson]:
    return (
        db.query(MemoryPerson)
        .filter(MemoryPerson.user_id == user_id)
        .order_by(MemoryPerson.date_modified.desc())
        .limit(limit)
        .all()
    )


def create_place(db: Session, *, user_id: int, data) -> MemoryPlace:
    place = MemoryPlace(
        user_id=user_id,
        name=data.name,
        place_type=data.place_type,
        description=data.description,
        address_label=data.address_label,
        city=data.city,
        latitude=data.latitude,
        longitude=data.longitude,
        confirmed_by_user=True,
    )
    db.add(place)
    db.commit()
    db.refresh(place)
    return place


def list_places(db: Session, *, user_id: int, limit: int = 20) -> list[MemoryPlace]:
    return (
        db.query(MemoryPlace)
        .filter(MemoryPlace.user_id == user_id)
        .order_by(MemoryPlace.date_modified.desc())
        .limit(limit)
        .all()
    )


def list_context_memories(
    db: Session,
    *,
    user_id: int,
    people_limit: int = 5,
    places_limit: int = 5,
) -> tuple[list[MemoryPerson], list[MemoryPlace]]:
    people = list_people(db, user_id=user_id, limit=people_limit)
    places = list_places(db, user_id=user_id, limit=places_limit)
    return people, places
