from sqlalchemy.orm import Session

from app.modules.ai_recognition.model import AiRecognitionHistory


def create_history(
    db: Session,
    *,
    user_id: int,
    mode: str,
    provider: str,
    model: str,
    fallback: bool,
    result_summary: str,
    items: list[str],
) -> AiRecognitionHistory:
    history = AiRecognitionHistory(
        user_id=user_id,
        mode=mode,
        provider=provider,
        model=model,
        fallback=fallback,
        result_summary=result_summary,
        items=items,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def list_recent_history(
    db: Session,
    *,
    user_id: int,
    limit: int = 5,
) -> list[AiRecognitionHistory]:
    return (
        db.query(AiRecognitionHistory)
        .filter(AiRecognitionHistory.user_id == user_id)
        .order_by(AiRecognitionHistory.date_created.desc())
        .limit(limit)
        .all()
    )


def count_history_since(
    db: Session,
    *,
    user_id: int,
    since,
    provider: str | None = None,
) -> int:
    query = db.query(AiRecognitionHistory).filter(
        AiRecognitionHistory.user_id == user_id,
        AiRecognitionHistory.date_created >= since,
    )

    if provider:
        query = query.filter(AiRecognitionHistory.provider == provider)

    return query.count()
