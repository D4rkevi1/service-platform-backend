import logging

from app.core.settings import settings
from app.modules.auditoria import service as audit_service
from app.modules.ai_recognition.providers import AiProviderError
from app.modules.ai_recognition.providers import recognize_with_gemini


logger = logging.getLogger("plataforma_servicios")

DEFAULT_MODEL = "fallback-local"
DEFAULT_PROVIDER = "plataforma-servicios"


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
    provider = settings.AI_PROVIDER.lower()
    model = settings.AI_MODEL
    fallback = False
    error = None

    try:
        result_text = _recognize_with_provider(
            mode=mode,
            photo_source=photo_source,
            language_code=language_code,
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
