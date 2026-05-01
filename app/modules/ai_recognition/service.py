import logging

from fastapi import HTTPException, status

from app.core.utils import now_colombia
from app.core.settings import settings
from app.modules.auditoria import service as audit_service
from app.modules.ai_recognition.providers import AiProviderError
from app.modules.ai_recognition.providers import recognize_with_gemini
from app.modules.ai_recognition import repository
from app.modules.memory import repository as memory_repository


logger = logging.getLogger("plataforma_servicios")

DEFAULT_MODEL = "fallback-local"
DEFAULT_PROVIDER = "plataforma-servicios"
MAX_HISTORY_SUMMARY_LENGTH = 600
MAX_MEMORY_CONTEXT_LENGTH = 1200


def _build_memory_context(db, *, user_id: int, mode: str):
    people_limit = 5 if mode in {"people", "environment"} else 2
    places_limit = 5 if mode in {"environment", "objects"} else 2
    people, places = memory_repository.list_context_memories(
        db,
        user_id=user_id,
        people_limit=people_limit,
        places_limit=places_limit,
    )
    lines = []

    if people:
        lines.append("People confirmed by user:")
        for person in people:
            detail = person.name
            if person.relationship:
                detail += f" ({person.relationship})"
            if person.description:
                detail += f": {person.description[:160]}"
            lines.append(f"- {detail}")

    if places:
        lines.append("Places confirmed by user:")
        for place in places:
            detail = place.name
            if place.place_type:
                detail += f" ({place.place_type})"
            if place.city:
                detail += f", {place.city}"
            if place.description:
                detail += f": {place.description[:160]}"
            lines.append(f"- {detail}")

    context = "\n".join(lines).strip()
    return context[:MAX_MEMORY_CONTEXT_LENGTH] if context else None


def _start_of_today():
    now = now_colombia()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _get_quota(db, *, user_id: int):
    since = _start_of_today()
    used_requests = repository.count_history_since(
        db,
        user_id=user_id,
        since=since,
    )
    used_gemini_requests = repository.count_history_since(
        db,
        user_id=user_id,
        since=since,
        provider="gemini",
    )

    return {
        "max_requests_per_day": settings.AI_MAX_REQUESTS_PER_USER_PER_DAY,
        "used_requests_today": used_requests,
        "remaining_requests_today": max(
            settings.AI_MAX_REQUESTS_PER_USER_PER_DAY - used_requests,
            0,
        ),
        "max_gemini_requests_per_day": settings.AI_MAX_GEMINI_REQUESTS_PER_USER_PER_DAY,
        "used_gemini_requests_today": used_gemini_requests,
        "remaining_gemini_requests_today": max(
            settings.AI_MAX_GEMINI_REQUESTS_PER_USER_PER_DAY - used_gemini_requests,
            0,
        ),
    }


def _enforce_quota(db, *, user_id: int):
    quota = _get_quota(db, user_id=user_id)

    if quota["remaining_requests_today"] <= 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Limite diario de reconocimientos alcanzado. "
                "Intenta de nuevo manana."
            ),
        )

    if settings.AI_PROVIDER.lower() == "gemini" and quota[
        "remaining_gemini_requests_today"
    ] <= 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Limite diario de Gemini alcanzado. "
                "Puedes seguir usando resultados guardados del historial."
            ),
        )


def _fallback_response(mode: str):
    if mode == "environment":
        return (
            "Modo demo activo. La imagen fue recibida correctamente. "
            "Cuando se configure cuota de IA, aqui se describira el entorno."
        ), [
            "imagen_recibida",
            "entorno_pendiente_ia",
        ]

    if mode == "people":
        return (
            "Modo demo activo. No reconozco a esta persona todavia. "
            "Cuando se configure IA, podras registrar e identificar personas."
        ), [
            "persona_sin_identificar",
        ]

    return (
        "Modo demo activo. La captura fue recibida por el modulo de objetos. "
        "Cuando se configure IA, se detectaran objetos, cantidades y posiciones."
    ), [
        "captura_recibida",
        "deteccion_pendiente_ia",
    ]


def _recognize_with_provider(
    *,
    mode: str,
    photo_source: str,
    language_code: str,
    memory_context: str | None,
):
    provider = settings.AI_PROVIDER.lower()

    if mode == "objects" and not settings.AI_GEMINI_OBJECTS_ENABLED:
        raise AiProviderError("Gemini object detection is disabled by cost policy")

    if provider != "gemini":
        raise AiProviderError("AI_PROVIDER is not gemini")

    if not settings.GOOGLE_GENAI_API_KEY:
        raise AiProviderError("GOOGLE_GENAI_API_KEY is not configured")

    return recognize_with_gemini(
        api_key=settings.GOOGLE_GENAI_API_KEY,
        model=settings.AI_MODEL,
        max_output_tokens=settings.AI_MAX_OUTPUT_TOKENS,
        mode=mode,
        photo_source=photo_source,
        language_code=language_code,
        memory_context=memory_context,
    )


def recognize(
    db,
    *,
    user_id: int,
    mode: str,
    photo_source: str,
    language_code: str,
    ip_address: str | None,
    request_id: str | None,
):
    _enforce_quota(db, user_id=user_id)

    provider = settings.AI_PROVIDER.lower()
    model = settings.AI_MODEL
    fallback = False
    error = None
    memory_context = _build_memory_context(db, user_id=user_id, mode=mode)

    try:
        result_text = _recognize_with_provider(
            mode=mode,
            photo_source=photo_source,
            language_code=language_code,
            memory_context=memory_context,
        )
        items = []
    except Exception as exc:
        if not settings.AI_FALLBACK_ENABLED:
            raise

        result_text, items = _fallback_response(mode)
        provider = DEFAULT_PROVIDER
        model = DEFAULT_MODEL
        fallback = True
        error = str(exc)
        logger.warning(
            "AI_RECOGNITION_PROVIDER_FAILED | provider=%s | model=%s | "
            "mode=%s | error=%s",
            settings.AI_PROVIDER,
            settings.AI_MODEL,
            mode,
            error,
        )

    audit_service._registrar_trazabilidad(
        db=db,
        modulo="ai",
        tabla="ai_recognition",
        accion=f"RECOGNIZE_{mode.upper()}",
        usuario=user_id,
        datos_anteriores=None,
        datos_nuevos={
            "mode": mode,
            "provider": provider,
            "model": model,
            "language_code": language_code,
            "photo_source_size": len(photo_source),
            "fallback": fallback,
            "error": error,
            "max_output_tokens": settings.AI_MAX_OUTPUT_TOKENS,
            "gemini_objects_enabled": settings.AI_GEMINI_OBJECTS_ENABLED,
            "memory_context_enabled": bool(memory_context),
        },
        detalle="AI recognition executed",
        usuario_id=user_id,
        ip_address=ip_address,
        request_id=request_id,
    )

    logger.info(
        "AI_RECOGNITION_EXECUTED | user_id=%s | mode=%s | provider=%s | "
        "model=%s | fallback=%s | source_size=%s",
        user_id,
        mode,
        provider,
        model,
        fallback,
        len(photo_source),
    )

    if result_text:
        repository.create_history(
            db,
            user_id=user_id,
            mode=mode,
            provider=provider,
            model=model,
            fallback=fallback,
            result_summary=result_text[:MAX_HISTORY_SUMMARY_LENGTH],
            items=items,
        )

    return {
        "mode": mode,
        "provider": provider,
        "model": model,
        "status": "ok",
        "result_text": result_text,
        "items": items,
        "fallback": fallback,
        "error": error,
    }


def list_history(db, *, user_id: int, limit: int = 5):
    bounded_limit = min(max(limit, 1), 20)
    return repository.list_recent_history(
        db,
        user_id=user_id,
        limit=bounded_limit,
    )


def get_quota(db, *, user_id: int):
    return _get_quota(db, user_id=user_id)
